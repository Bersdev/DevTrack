"""Cronograma semanal: vídeos e atividades planejados por dia, com progresso calculado."""

import pytest

from app.core import youtube
from app.core.config import get_settings

SCHEDULE = "/api/v1/schedule"
COURSES = "/api/v1/courses"
VIDEOS = "/api/v1/videos"

# 2026-11-23 é uma segunda-feira.
SEGUNDA = "2026-11-23"


@pytest.fixture(autouse=True)
def sem_chave(monkeypatch):
    monkeypatch.setattr(get_settings(), "youtube_api_key", "")
    monkeypatch.setattr(youtube, "oembed_title", lambda video_id: None)


def _video(client, minutos=30, titulo="Funções", video_id="aaaaaaaaaaa"):
    curso = client.post(COURSES, json={"title": "Python", "technology": "Python"}).json()
    video = client.post(f"{COURSES}/{curso['id']}/videos", json={"url": f"https://youtu.be/{video_id}", "title": titulo, "duration_minutes": minutos})
    assert video.status_code == 201, video.text
    return video.json()


def _agendar(client, data=SEGUNDA, **campos):
    resposta = client.post(SCHEDULE, json={"date": data, **campos})
    assert resposta.status_code == 201, resposta.text
    return resposta.json()


def _semana(client, inicio=SEGUNDA):
    resposta = client.get(SCHEDULE, params={"week_start": inicio})
    assert resposta.status_code == 200, resposta.text
    return resposta.json()


def test_agendar_video_usa_titulo_e_duracao_do_video(client):
    video = _video(client, 45)
    item = _agendar(client, video_id=video["id"])
    assert item["kind"] == "video" and item["title"] == "Funções"
    assert item["planned_minutes"] == 45 and item["done"] is False
    assert item["video_id"] == video["id"] and item["course_id"] == video["course_id"]


def test_agendar_video_aceita_minutos_proprios(client):
    video = _video(client, 45)
    assert _agendar(client, video_id=video["id"], planned_minutes=20)["planned_minutes"] == 20


def test_agendar_atividade_livre(client):
    item = _agendar(client, title="Resolver exercícios de listas", planned_minutes=60)
    assert item["kind"] == "free" and item["title"] == "Resolver exercícios de listas" and item["video_id"] is None


def test_precisa_de_video_ou_titulo(client):
    assert client.post(SCHEDULE, json={"date": SEGUNDA}).status_code == 422
    assert client.post(SCHEDULE, json={"date": SEGUNDA, "title": "X"}).status_code == 422  # sem minutos
    video = _video(client)
    assert client.post(SCHEDULE, json={"date": SEGUNDA, "title": "X", "video_id": video["id"]}).status_code == 422


def test_semana_tem_sete_dias_de_segunda_a_domingo(client):
    semana = _semana(client)
    assert semana["week_start"] == SEGUNDA and semana["week_end"] == "2026-11-29"
    assert [d["date"] for d in semana["days"]] == [f"2026-11-{n}" for n in range(23, 30)]
    assert all(d["items"] == [] and d["percent"] == 0 for d in semana["days"])


def test_qualquer_dia_da_semana_leva_a_segunda(client):
    assert _semana(client, "2026-11-26")["week_start"] == SEGUNDA
    assert _semana(client, "2026-11-29")["week_start"] == SEGUNDA


def test_itens_aparecem_no_dia_certo_e_somam_os_minutos(client):
    video = _video(client, 30)
    _agendar(client, "2026-11-23", video_id=video["id"])
    _agendar(client, "2026-11-23", title="Exercícios", planned_minutes=30)
    _agendar(client, "2026-11-25", title="Projeto", planned_minutes=90)
    semana = _semana(client)
    segunda, quarta = semana["days"][0], semana["days"][2]
    assert len(segunda["items"]) == 2 and segunda["planned_minutes"] == 60 and segunda["done_minutes"] == 0
    assert quarta["planned_minutes"] == 90
    assert semana["planned_minutes"] == 150 and semana["done_minutes"] == 0 and semana["percent"] == 0


def test_itens_de_outra_semana_nao_aparecem(client):
    _agendar(client, "2026-12-01", title="Depois", planned_minutes=30)
    assert _semana(client)["planned_minutes"] == 0
    assert _semana(client, "2026-11-30")["planned_minutes"] == 30


def test_assistir_o_video_conclui_o_item_do_cronograma(client):
    video = _video(client, 30)
    _agendar(client, video_id=video["id"])
    _agendar(client, title="Exercícios", planned_minutes=30)
    client.patch(f"{VIDEOS}/{video['id']}", json={"completed": True})
    segunda = _semana(client)["days"][0]
    assert [i["done"] for i in segunda["items"]] == [True, False]
    assert segunda["done_minutes"] == 30 and segunda["percent"] == 50


def test_concluir_atividade_livre_e_desfazer(client):
    item = _agendar(client, title="Exercícios", planned_minutes=40)
    feito = client.patch(f"{SCHEDULE}/{item['id']}", json={"done": True}).json()
    assert feito["done"] is True
    assert _semana(client)["percent"] == 100
    assert client.patch(f"{SCHEDULE}/{item['id']}", json={"done": False}).json()["done"] is False


def test_concluir_item_de_video_pelo_cronograma_assiste_o_video(client):
    video = _video(client, 30)
    item = _agendar(client, video_id=video["id"])
    xp = client.get("/api/v1/gamification").json()["xp"]
    assert client.patch(f"{SCHEDULE}/{item['id']}", json={"done": True}).json()["done"] is True
    assert client.get(f"{COURSES}/{video['course_id']}").json()["completed_videos"] == 1
    assert client.get("/api/v1/gamification").json()["xp"] > xp


def test_mover_de_dia_e_mudar_minutos(client):
    item = _agendar(client, title="Exercícios", planned_minutes=40)
    movido = client.patch(f"{SCHEDULE}/{item['id']}", json={"date": "2026-11-27", "planned_minutes": 25}).json()
    assert movido["date"] == "2026-11-27" and movido["planned_minutes"] == 25
    semana = _semana(client)
    assert semana["days"][0]["items"] == [] and semana["days"][4]["planned_minutes"] == 25


def test_remover_do_cronograma_nao_apaga_o_video(client):
    video = _video(client)
    item = _agendar(client, video_id=video["id"])
    assert client.delete(f"{SCHEDULE}/{item['id']}").status_code == 204
    assert _semana(client)["planned_minutes"] == 0
    assert client.get(f"{COURSES}/{video['course_id']}").json()["total_videos"] == 1


def test_apagar_o_video_tira_o_item_do_cronograma(client):
    video = _video(client)
    _agendar(client, video_id=video["id"])
    client.delete(f"{VIDEOS}/{video['id']}")
    assert _semana(client)["planned_minutes"] == 0


def test_cronograma_de_outra_pessoa_e_invisivel(client, other_client):
    video = _video(client)
    item = _agendar(client, video_id=video["id"])
    assert _semana(other_client)["planned_minutes"] == 0
    assert other_client.patch(f"{SCHEDULE}/{item['id']}", json={"done": True}).status_code == 404
    assert other_client.delete(f"{SCHEDULE}/{item['id']}").status_code == 404
    assert other_client.post(SCHEDULE, json={"date": SEGUNDA, "video_id": video["id"]}).status_code == 404


def test_minutos_e_datas_invalidos(client):
    assert client.post(SCHEDULE, json={"date": SEGUNDA, "title": "X", "planned_minutes": 0}).status_code == 422
    assert client.post(SCHEDULE, json={"date": SEGUNDA, "title": "X", "planned_minutes": 2000}).status_code == 422
    assert client.post(SCHEDULE, json={"date": "ontem", "title": "X", "planned_minutes": 10}).status_code == 422
    assert client.get(SCHEDULE, params={"week_start": "lixo"}).status_code == 422


def test_cronograma_exige_login(anonymous):
    assert anonymous.get(SCHEDULE).status_code == 401
    assert anonymous.post(SCHEDULE, json={"date": SEGUNDA, "title": "X", "planned_minutes": 10}).status_code == 401
