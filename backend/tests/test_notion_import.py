URL = "/api/v1/imports/notion"

PACOTE = {
    "notes": [
        {"key": "n-raiz", "title": "Caderno", "body": "Índice"},
        {"key": "n-w1", "title": "Semana 1", "parent_key": "n-raiz", "body": "- [x] tipos\n- [ ] loops"},
        {"key": "n-glo", "title": "Glossário", "parent_key": "n-raiz"},
    ],
    "courses": [
        {
            "title": "Curso de exemplo",
            "provider": "Plataforma",
            "url": "https://exemplo.com/curso",
            "status": "in_progress",
            "weeks": [
                {"key": "w0", "label": "Semana 0", "status": "done", "lecture_done": True, "pset_done": True},
                {"key": "w1", "label": "Semana 1", "status": "in_progress", "lecture_done": True, "note_key": "n-w1", "study_date": "2026-11-20"},
            ],
        }
    ],
    "checklists": [
        {"key": "c1", "scope": "week:2026-11-30", "text": "Primeiro", "done": True},
        {"key": "c2", "scope": "week:2026-11-30", "text": "Segundo", "done": False},
    ],
}


def test_previa_nao_grava_nada(client):
    resposta = client.post(URL, json={**PACOTE, "dry_run": True})
    assert resposta.status_code == 200, resposta.text
    assert resposta.json()["created"] == {"notes": 3, "courses": 1, "weeks": 2, "checklist": 2}
    assert client.get("/api/v1/notes").json() == []
    assert client.get("/api/v1/courses").json() == []


def test_importa_preservando_hierarquia_marcacoes_e_ligacoes(client):
    resultado = client.post(URL, json=PACOTE).json()
    assert resultado["created"] == {"notes": 3, "courses": 1, "weeks": 2, "checklist": 2}

    notas = {n["title"]: n for n in client.get("/api/v1/notes").json()}
    assert notas["Semana 1"]["parent_id"] == notas["Caderno"]["id"]
    assert notas["Glossário"]["parent_id"] == notas["Caderno"]["id"]

    curso = client.get("/api/v1/courses").json()[0]
    assert curso["status"] == "in_progress"
    semanas = client.get(f"/api/v1/courses/{curso['id']}/weeks").json()
    assert [s["label"] for s in semanas] == ["Semana 0", "Semana 1"]
    assert semanas[0]["status"] == "done" and semanas[0]["pset_done"] is True and semanas[0]["reviewed"] is False
    assert semanas[1]["note_id"] == notas["Semana 1"]["id"]
    assert semanas[1]["study_date"] == "2026-11-20"

    itens = client.get("/api/v1/checklist", params={"scope": "week:2026-11-30"}).json()
    assert [(i["text"], i["done"]) for i in itens] == [("Primeiro", True), ("Segundo", False)]


def test_reimportar_nao_duplica_nem_sobrescreve_edicoes(client):
    client.post(URL, json=PACOTE)
    nota = next(n for n in client.get("/api/v1/notes").json() if n["title"] == "Semana 1")
    client.patch(f"/api/v1/notes/{nota['id']}", json={"body": "editado no DevTrack"})

    resultado = client.post(URL, json=PACOTE).json()
    assert resultado["created"] == {"notes": 0, "courses": 0, "weeks": 0, "checklist": 0}
    assert resultado["skipped"] == {"notes": 3, "courses": 1, "weeks": 2, "checklist": 2}
    assert len(client.get("/api/v1/notes").json()) == 3
    assert client.get(f"/api/v1/notes/{nota['id']}").json()["body"] == "editado no DevTrack"


def test_curso_com_mesmo_nome_e_reaproveitado(client):
    client.post("/api/v1/courses", json={"title": "Curso de exemplo"})
    resultado = client.post(URL, json=PACOTE).json()
    assert resultado["created"]["courses"] == 0
    assert len(client.get("/api/v1/courses").json()) == 1


def test_referencia_a_nota_inexistente_e_recusada_sem_gravar(client):
    ruim = {"notes": [{"key": "a", "title": "A", "parent_key": "nao-existe"}]}
    assert client.post(URL, json=ruim).status_code == 422
    assert client.get("/api/v1/notes").json() == []


def test_escopo_de_checklist_invalido_e_recusado(client):
    ruim = {"checklists": [{"key": "x", "scope": "week:2026-12-01", "text": "terça"}]}
    assert client.post(URL, json=ruim).status_code == 422


def test_dados_ficam_na_conta_de_quem_importou(client, other_client):
    client.post(URL, json=PACOTE)
    assert other_client.get("/api/v1/notes").json() == []
    # A mesma origem importada por outra pessoa cria registros dela, sem tocar nos da primeira.
    assert other_client.post(URL, json=PACOTE).json()["created"]["notes"] == 3
    assert len(client.get("/api/v1/notes").json()) == 3


def test_ciclo_entre_paginas_maes_e_recusado_sem_gravar(client):
    ciclo = {"notes": [{"key": "a", "title": "A", "parent_key": "b"}, {"key": "b", "title": "B", "parent_key": "a"}]}
    assert client.post(URL, json=ciclo).status_code == 422
    dentro_de_si = {"notes": [{"key": "c", "title": "C", "parent_key": "c"}]}
    assert client.post(URL, json=dentro_de_si).status_code == 422
    assert client.get("/api/v1/notes").json() == []
