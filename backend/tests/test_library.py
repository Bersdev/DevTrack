"""Biblioteca de vídeos: cursos por tecnologia, vídeos do YouTube, progresso e importação de playlist."""

import pytest

from app.core import youtube
from app.core.config import get_settings

COURSES = "/api/v1/courses"
VIDEOS = "/api/v1/videos"
LIBRARY = "/api/v1/library"
PATHS = "/api/v1/learning-paths"


@pytest.fixture
def sem_chave(monkeypatch):
    monkeypatch.setattr(get_settings(), "youtube_api_key", "")
    monkeypatch.setattr(youtube, "oembed_title", lambda video_id: None)


@pytest.fixture
def youtube_falso(monkeypatch):
    """API do YouTube simulada: nenhuma chamada sai para a internet nos testes."""
    monkeypatch.setattr(get_settings(), "youtube_api_key", "chave-de-teste")
    videos = {
        "aaaaaaaaaaa": {"title": "Variáveis", "duration_minutes": 12},
        "bbbbbbbbbbb": {"title": "Funções", "duration_minutes": 25},
        "ccccccccccc": {"title": "Listas", "duration_minutes": 61},
    }
    monkeypatch.setattr(youtube, "fetch_videos", lambda ids: {i: videos[i] for i in ids if i in videos})
    monkeypatch.setattr(
        youtube,
        "fetch_playlist",
        lambda playlist_id: ("Python do zero", ["aaaaaaaaaaa", "bbbbbbbbbbb", "ccccccccccc"]),
    )
    return videos


def _curso(client, titulo="Python do zero", tecnologia="Python"):
    resposta = client.post(COURSES, json={"title": titulo, "technology": tecnologia, "description": "Curso de referência"})
    assert resposta.status_code == 201, resposta.text
    return resposta.json()


def _video(client, curso_id, url="https://youtu.be/aaaaaaaaaaa", **campos):
    corpo = {"url": url, "title": "Aula", "duration_minutes": 10, **campos}
    resposta = client.post(f"{COURSES}/{curso_id}/videos", json=corpo)
    assert resposta.status_code == 201, resposta.text
    return resposta.json()


# ---------- links do YouTube ----------


@pytest.mark.parametrize(
    "url,esperado",
    [
        ("https://www.youtube.com/watch?v=aaaaaaaaaaa", ("aaaaaaaaaaa", None)),
        ("https://youtu.be/aaaaaaaaaaa?t=30", ("aaaaaaaaaaa", None)),
        ("https://m.youtube.com/watch?v=aaaaaaaaaaa&list=PLxyz_123", ("aaaaaaaaaaa", "PLxyz_123")),
        ("https://www.youtube.com/embed/aaaaaaaaaaa", ("aaaaaaaaaaa", None)),
        ("https://www.youtube.com/shorts/aaaaaaaaaaa", ("aaaaaaaaaaa", None)),
        ("https://www.youtube.com/playlist?list=PLxyz_123", (None, "PLxyz_123")),
        ("https://evil.com/watch?v=aaaaaaaaaaa", (None, None)),
        ("javascript:alert(1)", (None, None)),
        ("https://www.youtube.com/watch?v=curto", (None, None)),
        ("https://www.youtube.com/watch?v=aaaaaaaaaaa\"><script>", (None, None)),
    ],
)
def test_le_o_id_do_video_e_da_playlist_so_de_links_do_youtube(url, esperado):
    assert youtube.parse_url(url) == esperado


@pytest.mark.parametrize("iso,minutos", [("PT12M", 12), ("PT1H1M30S", 62), ("PT45S", 1), ("PT0S", 0), ("P0D", 0), ("lixo", 0)])
def test_duracao_do_youtube_vira_minutos_inteiros(iso, minutos):
    assert youtube.iso_minutes(iso) == minutos


# ---------- cursos e vídeos ----------


def test_curso_com_tecnologia_e_videos_em_ordem(client, sem_chave):
    curso = _curso(client)
    assert curso["technology"] == "Python"
    _video(client, curso["id"], "https://youtu.be/aaaaaaaaaaa", title="Variáveis", duration_minutes=12)
    _video(client, curso["id"], "https://www.youtube.com/watch?v=bbbbbbbbbbb", title="Funções", duration_minutes=25)

    detalhe = client.get(f"{COURSES}/{curso['id']}").json()
    assert [v["title"] for v in detalhe["videos"]] == ["Variáveis", "Funções"]
    assert detalhe["videos"][0]["youtube_id"] == "aaaaaaaaaaa"
    assert detalhe["total_videos"] == 2 and detalhe["total_minutes"] == 37
    assert detalhe["thumbnail_url"] == "https://i.ytimg.com/vi/aaaaaaaaaaa/hqdefault.jpg"


def test_video_com_link_invalido_e_recusado(client, sem_chave):
    curso = _curso(client)
    for url in ("https://vimeo.com/123", "javascript:alert(1)", "https://youtube.com/watch?v=x"):
        resposta = client.post(f"{COURSES}/{curso['id']}/videos", json={"url": url, "title": "X"})
        assert resposta.status_code == 422, url


def test_sem_chave_o_titulo_vem_do_oembed_ou_e_obrigatorio(client, monkeypatch, sem_chave):
    curso = _curso(client)
    sem_titulo = client.post(f"{COURSES}/{curso['id']}/videos", json={"url": "https://youtu.be/aaaaaaaaaaa"})
    assert sem_titulo.status_code == 422
    monkeypatch.setattr(youtube, "oembed_title", lambda video_id: "Título do YouTube")
    video = client.post(f"{COURSES}/{curso['id']}/videos", json={"url": "https://youtu.be/aaaaaaaaaaa"}).json()
    assert video["title"] == "Título do YouTube" and video["duration_minutes"] == 0


def test_com_chave_titulo_e_duracao_vem_da_api(client, youtube_falso):
    curso = _curso(client)
    video = client.post(f"{COURSES}/{curso['id']}/videos", json={"url": "https://youtu.be/ccccccccccc"}).json()
    assert video["title"] == "Listas" and video["duration_minutes"] == 61


def test_concluir_video_da_progresso_xp_e_atividade(client, sem_chave):
    curso = _curso(client)
    v1 = _video(client, curso["id"], title="A")
    _video(client, curso["id"], "https://youtu.be/bbbbbbbbbbb", title="B")
    xp_antes = client.get("/api/v1/gamification").json()["xp"]

    assert client.patch(f"{VIDEOS}/{v1['id']}", json={"completed": True}).json()["completed_at"]
    detalhe = client.get(f"{COURSES}/{curso['id']}").json()
    assert detalhe["completed_videos"] == 1 and detalhe["progress_percent"] == 50
    assert client.get("/api/v1/gamification").json()["xp"] > xp_antes
    assert "Vídeo assistido: A" in [a["title"] for a in client.get("/api/v1/dashboard").json()["recent_activity"]]

    client.patch(f"{VIDEOS}/{v1['id']}", json={"completed": False})
    assert client.get(f"{COURSES}/{curso['id']}").json()["completed_videos"] == 0
    assert client.get("/api/v1/gamification").json()["xp"] == xp_antes


def test_continuar_de_onde_parou(client, sem_chave):
    assert client.get(f"{LIBRARY}/continue").json() is None
    curso = _curso(client)
    v1 = _video(client, curso["id"], title="A")
    v2 = _video(client, curso["id"], "https://youtu.be/bbbbbbbbbbb", title="B")

    client.patch(f"{VIDEOS}/{v1['id']}", json={"last_position_seconds": 95})
    atual = client.get(f"{LIBRARY}/continue").json()
    assert atual["video"]["id"] == v1["id"] and atual["video"]["last_position_seconds"] == 95
    assert atual["course"]["id"] == curso["id"]

    client.patch(f"{VIDEOS}/{v1['id']}", json={"completed": True})
    assert client.get(f"{LIBRARY}/continue").json()["video"]["id"] == v2["id"]


def test_biblioteca_agrupa_por_tecnologia(client, sem_chave):
    py = _curso(client, "Python do zero", "Python")
    _curso(client, "SQL básico", "SQL")
    _curso(client, "Python avançado", "python")
    v = _video(client, py["id"], duration_minutes=30)
    client.patch(f"{VIDEOS}/{v['id']}", json={"completed": True})

    grupos = {g["technology"]: g for g in client.get(LIBRARY).json()}
    assert grupos["Python"]["courses"] == 2
    assert grupos["Python"]["completed_videos"] == 1 and grupos["Python"]["completed_minutes"] == 30
    assert grupos["SQL"]["courses"] == 1


def test_apagar_curso_apaga_os_videos(client, sem_chave):
    curso = _curso(client)
    video = _video(client, curso["id"])
    assert client.delete(f"{COURSES}/{curso['id']}").status_code == 204
    assert client.patch(f"{VIDEOS}/{video['id']}", json={"completed": True}).status_code == 404


def test_cursos_e_videos_de_outra_pessoa_sao_invisiveis(client, other_client, sem_chave):
    curso = _curso(client)
    video = _video(client, curso["id"])
    assert other_client.get(f"{COURSES}/{curso['id']}").status_code == 404
    assert other_client.post(f"{COURSES}/{curso['id']}/videos", json={"url": "https://youtu.be/bbbbbbbbbbb", "title": "X"}).status_code == 404
    assert other_client.patch(f"{VIDEOS}/{video['id']}", json={"completed": True}).status_code == 404
    assert other_client.delete(f"{VIDEOS}/{video['id']}").status_code == 404
    assert other_client.get(LIBRARY).json() == []
    assert other_client.get(f"{LIBRARY}/continue").json() is None


# ---------- importar playlist ----------


def test_importar_playlist_sem_chave_explica_como_configurar(client, sem_chave):
    resposta = client.post(f"{COURSES}/import-playlist", json={"url": "https://www.youtube.com/playlist?list=PLabc", "technology": "Python"})
    assert resposta.status_code == 503
    assert "YOUTUBE_API_KEY" in resposta.json()["detail"]


def test_importar_playlist_cria_curso_com_videos_em_ordem(client, youtube_falso):
    resposta = client.post(f"{COURSES}/import-playlist", json={"url": "https://www.youtube.com/playlist?list=PLabc", "technology": "Python"})
    assert resposta.status_code == 201, resposta.text
    curso = resposta.json()
    assert curso["title"] == "Python do zero" and curso["technology"] == "Python"
    assert [v["title"] for v in curso["videos"]] == ["Variáveis", "Funções", "Listas"]
    assert curso["total_minutes"] == 98


def test_importar_link_sem_playlist_e_recusado(client, youtube_falso):
    resposta = client.post(f"{COURSES}/import-playlist", json={"url": "https://youtu.be/aaaaaaaaaaa", "technology": "Python"})
    assert resposta.status_code == 422


# ---------- roadmap vira curso ----------


def test_roadmap_vira_curso_com_os_links_do_youtube(client, youtube_falso):
    trilha = client.post(PATHS, json={"title": "Back-end", "technology": "Python"}).json()
    etapa = client.post(f"{PATHS}/{trilha['id']}/stages", json={"title": "Fundamentos"}).json()
    for titulo, url in [("Variáveis", "https://youtu.be/aaaaaaaaaaa"), ("Leitura", "https://docs.python.org"), ("Funções", "https://www.youtube.com/watch?v=bbbbbbbbbbb")]:
        client.post(f"/api/v1/learning-stages/{etapa['id']}/items", json={"title": titulo, "url": url})

    resposta = client.post(f"{PATHS}/{trilha['id']}/to-course")
    assert resposta.status_code == 201, resposta.text
    curso = resposta.json()
    assert curso["title"] == "Back-end" and curso["technology"] == "Python"
    assert [v["title"] for v in curso["videos"]] == ["Variáveis", "Funções"]
    assert client.get(f"{PATHS}/{trilha['id']}").status_code == 200  # o roadmap continua existindo


def test_roadmap_sem_videos_nao_vira_curso(client, sem_chave):
    trilha = client.post(PATHS, json={"title": "Leituras"}).json()
    assert client.post(f"{PATHS}/{trilha['id']}/to-course").status_code == 422
