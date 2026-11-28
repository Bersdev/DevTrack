"""Desempenho: vídeos assistidos por tecnologia e por dia, calculados dos registros reais."""

from datetime import timedelta

import pytest
from sqlalchemy import select

from app.core import youtube
from app.core.config import get_settings
from app.core.database import utcnow
from app.modules.learning.models import Video

COURSES = "/api/v1/courses"
VIDEOS = "/api/v1/videos"
PERFORMANCE = "/api/v1/library/performance"


@pytest.fixture(autouse=True)
def sem_chave(monkeypatch):
    monkeypatch.setattr(get_settings(), "youtube_api_key", "")
    monkeypatch.setattr(youtube, "oembed_title", lambda video_id: None)


def _curso_com_videos(client, tecnologia, minutos):
    curso = client.post(COURSES, json={"title": f"Curso {tecnologia}", "technology": tecnologia}).json()
    ids = []
    for posicao, duracao in enumerate(minutos):
        video = client.post(
            f"{COURSES}/{curso['id']}/videos",
            json={"url": f"https://youtu.be/{tecnologia[:2].lower()}{posicao:09d}", "title": f"Aula {posicao}", "duration_minutes": duracao},
        )
        assert video.status_code == 201, video.text
        ids.append(video.json()["id"])
    return ids


def _concluir(client, *ids):
    for video_id in ids:
        assert client.patch(f"{VIDEOS}/{video_id}", json={"completed": True}).status_code == 200


def _recuar(db, video_id, dias):
    video = db.scalar(select(Video).where(Video.id == video_id))
    video.completed_at = utcnow() - timedelta(days=dias)
    db.commit()


def test_sem_videos_assistidos_tudo_zera(client):
    dados = client.get(PERFORMANCE, params={"days": 30}).json()
    assert dados["days"] == 30
    assert dados["videos"] == 0 and dados["minutes"] == 0 and dados["by_technology"] == []
    assert len(dados["daily"]) == 30 and all(d["minutes"] == 0 for d in dados["daily"])


def test_soma_videos_e_minutos_por_tecnologia(client):
    py = _curso_com_videos(client, "Python", [10, 20, 30])
    sql = _curso_com_videos(client, "SQL", [15])
    _concluir(client, py[0], py[1], sql[0])
    dados = client.get(PERFORMANCE, params={"days": 7}).json()
    assert dados["videos"] == 3 and dados["minutes"] == 45
    por_tecnologia = {g["technology"]: g for g in dados["by_technology"]}
    assert por_tecnologia["Python"]["videos"] == 2 and por_tecnologia["Python"]["minutes"] == 30
    assert por_tecnologia["SQL"]["minutes"] == 15
    assert [g["technology"] for g in dados["by_technology"]] == ["Python", "SQL"]  # mais minutos primeiro
    assert dados["daily"][-1]["videos"] == 3 and dados["daily"][-1]["minutes"] == 45


def test_periodo_deixa_de_fora_o_que_foi_assistido_antes(client, db):
    ids = _curso_com_videos(client, "Python", [10, 10, 10])
    _concluir(client, *ids)
    _recuar(db, ids[1], 20)
    _recuar(db, ids[2], 100)
    assert client.get(PERFORMANCE, params={"days": 7}).json()["videos"] == 1
    assert client.get(PERFORMANCE, params={"days": 30}).json()["videos"] == 2
    assert client.get(PERFORMANCE, params={"days": 365}).json()["videos"] == 3


def test_compara_com_o_periodo_anterior(client, db):
    ids = _curso_com_videos(client, "Python", [10, 20, 30])
    _concluir(client, *ids)
    _recuar(db, ids[1], 10)  # período anterior de 7 dias: de 14 a 7 dias atrás
    _recuar(db, ids[2], 12)
    dados = client.get(PERFORMANCE, params={"days": 7}).json()
    assert dados["videos"] == 1
    assert dados["previous"] == {"videos": 2, "minutes": 50}


def test_inclui_o_tempo_de_estudo_registrado_no_periodo(client):
    from datetime import date

    client.post("/api/v1/study-sessions", json={"study_date": str(date.today()), "duration_minutes": 45, "technologies": ["Python"]})
    assert client.get(PERFORMANCE, params={"days": 7}).json()["study_minutes"] == 45


def test_cursos_sem_tecnologia_ficam_em_outros(client):
    curso = client.post(COURSES, json={"title": "Solto"}).json()
    video = client.post(f"{COURSES}/{curso['id']}/videos", json={"url": "https://youtu.be/aaaaaaaaaaa", "title": "A", "duration_minutes": 5}).json()
    _concluir(client, video["id"])
    assert client.get(PERFORMANCE, params={"days": 7}).json()["by_technology"][0]["technology"] == "Outros"


def test_periodos_validos_e_isolamento(client, other_client):
    ids = _curso_com_videos(client, "Python", [10])
    _concluir(client, ids[0])
    assert other_client.get(PERFORMANCE, params={"days": 30}).json()["videos"] == 0
    for dias in (0, 6, 366, "abc"):
        assert client.get(PERFORMANCE, params={"days": dias}).status_code == 422
    assert client.get(PERFORMANCE).json()["days"] == 30  # padrão


def test_desempenho_exige_login(anonymous):
    assert anonymous.get(PERFORMANCE).status_code == 401
