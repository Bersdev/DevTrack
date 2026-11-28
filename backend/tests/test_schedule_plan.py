"""Cronograma automático: distribui vídeos dos cursos e tópicos dos mapas pelos dias, conforme o tempo disponível."""

from datetime import date, timedelta

import pytest

from app.core import youtube
from app.core.config import get_settings
from app.modules.schedule.planner import Entry, plan

SCHEDULE = "/api/v1/schedule"
COURSES = "/api/v1/courses"
VIDEOS = "/api/v1/videos"
MAPS = "/api/v1/maps"
SEGUNDA = "2026-11-30"  # segunda-feira


def d(n):
    return date(2026, 11, 29) + timedelta(days=n)  # d(1) = segunda 30/11


# ---------- planejador (função pura) ----------


def _e(nome, minutos):
    return Entry(nome, minutos)


def test_enche_cada_dia_ate_o_limite_e_segue_para_o_proximo():
    dias = [(d(1), 60), (d(2), 60)]
    resultado = plan([[_e("a", 30), _e("b", 30), _e("c", 30), _e("d", 30)]], dias)
    assert [(dia, e.key) for dia, e in resultado] == [(d(1), "a"), (d(1), "b"), (d(2), "c"), (d(2), "d")]


def test_alterna_entre_as_fontes():
    resultado = plan([[_e("a1", 20), _e("a2", 20)], [_e("b1", 20), _e("b2", 20)]], [(d(1), 40), (d(2), 40)])
    assert [e.key for _, e in resultado] == ["a1", "b1", "a2", "b2"]


def test_item_maior_que_o_dia_entra_sozinho_em_dia_vazio_e_nao_estoura_dia_com_outros():
    resultado = plan([[_e("curto", 20), _e("longo", 90)]], [(d(1), 60), (d(2), 60)])
    assert [(dia, e.key) for dia, e in resultado] == [(d(1), "curto"), (d(2), "longo")]
    sozinho = plan([[_e("longo", 90)]], [(d(1), 60)])
    assert [(dia, e.key) for dia, e in sozinho] == [(d(1), "longo")]


def test_dias_sem_tempo_sao_pulados_e_a_fila_acaba_sem_erro():
    resultado = plan([[_e("a", 30), _e("b", 30)]], [(d(1), 0), (d(2), 30), (d(3), 30), (d(4), 30)])
    assert [(dia, e.key) for dia, e in resultado] == [(d(2), "a"), (d(3), "b")]
    assert plan([], [(d(1), 60)]) == []


def test_fonte_grande_nao_trava_as_outras():
    resultado = plan([[_e("g1", 50), _e("g2", 50)], [_e("p1", 10), _e("p2", 10)]], [(d(1), 60)])
    assert {e.key for _, e in resultado} == {"g1", "p1", "p2"} or {e.key for _, e in resultado} == {"g1", "p1"}
    assert sum(e.minutes for _, e in resultado) <= 60


# ---------- rota ----------


@pytest.fixture(autouse=True)
def sem_chave(monkeypatch):
    monkeypatch.setattr(get_settings(), "youtube_api_key", "")
    monkeypatch.setattr(youtube, "oembed_title", lambda video_id: None)


def _curso(client, minutos, titulo="Python"):
    curso = client.post(COURSES, json={"title": titulo, "technology": "Python"}).json()
    ids = []
    for posicao, duracao in enumerate(minutos):
        resposta = client.post(f"{COURSES}/{curso['id']}/videos", json={"url": f"https://youtu.be/{titulo[:2].lower()}{posicao:09d}", "title": f"Aula {posicao + 1}", "duration_minutes": duracao})
        assert resposta.status_code == 201, resposta.text
        ids.append(resposta.json()["id"])
    return curso["id"], ids


def _mapa(client, topicos=3):
    texto = "# Meu mapa\n## Fase\n" + "\n".join(f"- Tópico {n}" for n in range(1, topicos))
    resposta = client.post(f"{MAPS}/import", json={"content": texto})
    assert resposta.status_code == 201, resposta.text
    return resposta.json()


UM_POR_DIA = [60, 60, 60, 60, 60, 0, 0]


def _gerar(client, **campos):
    corpo = {"start": SEGUNDA, "weeks": 1, "minutes_per_day": UM_POR_DIA, **campos}
    return client.post(f"{SCHEDULE}/generate", json=corpo)


def _semana(client, inicio=SEGUNDA):
    return client.get(SCHEDULE, params={"week_start": inicio}).json()


def test_gera_a_semana_com_os_videos_do_curso(client):
    _curso(client, [30, 30, 30, 30, 30, 30])
    resposta = _gerar(client)
    assert resposta.status_code == 201, resposta.text
    assert resposta.json()["created"] == 6
    semana = _semana(client)
    assert [len(dia["items"]) for dia in semana["days"]] == [2, 2, 2, 0, 0, 0, 0]
    assert all(dia["planned_minutes"] <= 60 for dia in semana["days"])
    assert semana["days"][0]["items"][0]["kind"] == "video"


def test_semanas_a_mais_e_fim_de_semana_sem_tempo(client):
    _curso(client, [60] * 8)
    _gerar(client, weeks=2)
    assert _semana(client)["planned_minutes"] == 300 and _semana(client, "2026-12-07")["planned_minutes"] == 180


def test_pula_videos_ja_assistidos(client):
    _, ids = _curso(client, [30, 30, 30])
    client.patch(f"{VIDEOS}/{ids[0]}", json={"completed": True})
    assert _gerar(client).json()["created"] == 2


def test_nao_duplica_o_que_ja_esta_agendado(client):
    _curso(client, [30, 30, 30])
    _gerar(client)
    segunda = _gerar(client)
    assert segunda.status_code == 201 and segunda.json()["created"] == 0
    assert _semana(client)["planned_minutes"] == 90


def test_inclui_topicos_do_mapa_com_minutos_por_topico(client):
    mapa = _mapa(client, 4)
    resposta = _gerar(client, topic_minutes=20)
    assert resposta.json()["created"] == 4  # a fase e três subtópicos
    itens = [i for dia in _semana(client)["days"] for i in dia["items"]]
    assert {i["kind"] for i in itens} == {"map"} and all(i["planned_minutes"] == 20 for i in itens)
    assert itens[0]["map_id"] == mapa["id"] and itens[0]["node_id"]


def test_alterna_cursos_e_mapas(client):
    _curso(client, [20, 20, 20])
    _mapa(client, 3)
    _gerar(client, topic_minutes=20, minutes_per_day=[40, 0, 0, 0, 0, 0, 0])
    tipos = [i["kind"] for i in _semana(client)["days"][0]["items"]]
    assert set(tipos) == {"video", "map"}


def test_concluir_topico_no_mapa_conclui_o_item_do_cronograma_e_vice_versa(client):
    mapa = _mapa(client, 3)
    _gerar(client)
    primeiro = next(i for dia in _semana(client)["days"] for i in dia["items"])
    client.put(f"{MAPS}/{mapa['id']}/nodes/{primeiro['node_id']}", json={"status": "done"})
    assert next(i for dia in _semana(client)["days"] for i in dia["items"] if i["id"] == primeiro["id"])["done"] is True
    segundo = [i for dia in _semana(client)["days"] for i in dia["items"] if not i["done"]][0]
    assert client.patch(f"{SCHEDULE}/{segundo['id']}", json={"done": True}).json()["done"] is True
    estados = {n["id"]: n["status"] for n in client.get(f"{MAPS}/{mapa['id']}").json()["nodes_state"]}
    assert estados[segundo["node_id"]] == "done"


def test_substituir_apaga_so_o_automatico_nao_concluido(client):
    _curso(client, [30, 30, 30, 30])
    client.post(SCHEDULE, json={"date": SEGUNDA, "title": "Manual", "planned_minutes": 20})
    _gerar(client)
    primeiro = next(i for dia in _semana(client)["days"] for i in dia["items"] if i["kind"] == "video")
    client.patch(f"{SCHEDULE}/{primeiro['id']}", json={"done": True})
    resposta = _gerar(client, replace=True, minutes_per_day=[30, 0, 0, 0, 0, 0, 0])
    assert resposta.status_code == 201
    itens = [i for dia in _semana(client)["days"] for i in dia["items"]]
    assert "Manual" in [i["title"] for i in itens] and primeiro["id"] in [i["id"] for i in itens]
    assert len([i for i in itens if i["kind"] == "video" and not i["done"]]) == 1  # cabe 30 min na segunda


def test_so_usa_as_fontes_escolhidas(client):
    c1, _ = _curso(client, [30, 30], "Python")
    _curso(client, [30, 30], "SQL")
    _mapa(client, 3)
    resposta = _gerar(client, course_ids=[c1], map_ids=[])
    assert resposta.json()["created"] == 2
    assert {i["kind"] for dia in _semana(client)["days"] for i in dia["items"]} == {"video"}


def test_entradas_invalidas(client, other_client):
    _curso(client, [30])
    assert _gerar(client, minutes_per_day=[0] * 7).status_code == 422
    assert _gerar(client, minutes_per_day=[60] * 6).status_code == 422
    assert _gerar(client, minutes_per_day=[2000] + [60] * 6).status_code == 422
    assert _gerar(client, weeks=0).status_code == 422
    assert _gerar(client, weeks=105).status_code == 422
    assert _gerar(client, start="ontem").status_code == 422
    assert _gerar(client, topic_minutes=0).status_code == 422
    assert _gerar(client, course_ids=[99999]).status_code == 404
    assert _gerar(client, map_ids=[99999]).status_code == 404
    curso_de_outra_pessoa, _ = _curso(other_client, [30], "Outro")
    assert _gerar(client, course_ids=[curso_de_outra_pessoa]).status_code == 404


def test_sem_nada_para_estudar_explica(client):
    resposta = _gerar(client)
    assert resposta.status_code == 422 and "nada" in resposta.json()["detail"].lower()


def test_geracao_exige_login(anonymous):
    assert anonymous.post(f"{SCHEDULE}/generate", json={"start": SEGUNDA, "weeks": 1, "minutes_per_day": UM_POR_DIA}).status_code == 401


def test_resumo_diz_quanto_foi_distribuido_e_quando_acaba(client):
    _curso(client, [60] * 10)  # 10 h de aulas
    resposta = _gerar(client, weeks=1).json()  # 5 dias de 60 min por semana
    assert resposta["created"] == 5 and resposta["planned_minutes"] == 300
    assert resposta["left_over_minutes"] == 300  # as outras 5 h não cabem numa semana
    assert resposta["first_date"] == "2026-11-30" and resposta["last_date"] == "2026-12-04"


def test_planeja_ate_terminar_em_muitas_semanas(client):
    _curso(client, [60] * 20)  # 20 h
    resposta = _gerar(client, weeks=4).json()
    assert resposta["left_over_minutes"] == 0 and resposta["created"] == 20
    assert resposta["last_date"] == "2026-12-25"  # 4 semanas de 5 dias
    assert _gerar(client, weeks=104).status_code == 201


def test_resumo_quando_nada_novo_cabe(client):
    _curso(client, [30, 30])
    _gerar(client)
    segunda = _gerar(client).json()
    assert segunda["created"] == 0 and segunda["planned_minutes"] == 0 and segunda["first_date"] is None and segunda["last_date"] is None
