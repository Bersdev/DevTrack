URL = "/api/v1/imports/notion"
TIPOS = ("notes", "courses", "weeks", "checklist", "phases", "pipeline", "hour_targets", "posts", "jobs", "goals", "projects")


def contagem(**valores):
    """Contagem completa do resultado: o que não foi informado é zero."""
    return {tipo: valores.get(tipo, 0) for tipo in TIPOS}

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
    assert resposta.json()["created"] == contagem(notes=3, courses=1, weeks=2, checklist=2)
    assert client.get("/api/v1/notes").json() == []
    assert client.get("/api/v1/courses").json() == []


def test_importa_preservando_hierarquia_marcacoes_e_ligacoes(client):
    resultado = client.post(URL, json=PACOTE).json()
    assert resultado["created"] == contagem(notes=3, courses=1, weeks=2, checklist=2)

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
    assert resultado["created"] == contagem()
    assert resultado["skipped"] == contagem(notes=3, courses=1, weeks=2, checklist=2)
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


# ---------- plano, carreira, metas e projetos (fases 2 e 3) ----------

PLANO = {
    "phases": [
        {"key": "f-a", "number": "A", "name": "CS50", "start_date": "2026-12-07", "end_date": "2027-01-17", "status": "in_progress", "done_when": "Projeto final"},
        {"key": "f-b", "number": "B", "name": "Web"},
    ],
    "pipeline": [
        {"key": "p1", "pipeline": "book", "title": "Livro 1", "status": "active", "phase_key": "f-a"},
        {"key": "p2", "pipeline": "book", "title": "Livro 2"},
        {"key": "p3", "pipeline": "free_study", "title": "Leituras soltas"},
    ],
    "hour_targets": [
        {"key": "h1", "activity": "CS50", "weekly_minutes": 600, "end_date": "2027-01-17"},
        {"key": "h2", "activity": "CS50", "weekly_minutes": 300, "start_date": "2027-01-18"},
    ],
    "projects": [
        {"name": "Projeto final", "status": "planning", "requirements": "Usar SQL", "phase_key": "f-a"},
    ],
    "posts": [
        {"key": "post1", "title": "Terminei a semana 0", "kind": "short", "planned_date": "2026-12-14", "phase_key": "f-a"},
        {"key": "post2", "title": "Meu projeto final", "kind": "project", "project": "Projeto final"},
    ],
    "jobs": [
        {"key": "j1", "company": "Empresa", "role": "Estágio", "priority": "first", "min_semester": 3, "url": "https://exemplo.com/vaga"},
    ],
    "goals": [{"title": "Concluir o CS50", "target_value": 1, "due_date": "2027-01-17"}],
    "courses": [
        {"title": "CS50x", "role": "main", "cost": "Grátis", "language": "Inglês", "hours": 120, "why_watch": "Base", "phase_key": "f-a"},
    ],
}


def test_importa_plano_carreira_metas_e_projetos(client):
    resultado = client.post(URL, json=PLANO)
    assert resultado.status_code == 200, resultado.text
    assert resultado.json()["created"] == contagem(
        phases=2, pipeline=3, hour_targets=2, posts=2, jobs=1, goals=1, projects=1, courses=1
    )

    fases = {f["number"]: f for f in client.get("/api/v1/planning/phases").json()}
    assert fases["A"]["status"] == "in_progress" and fases["A"]["duration_days"] == 42
    itens = {i["title"]: i for i in client.get("/api/v1/planning/pipeline").json()}
    assert itens["Livro 1"]["status"] == "active" and itens["Livro 1"]["phase_id"] == fases["A"]["id"]
    metas_horas = client.get("/api/v1/planning/hour-targets").json()
    assert sorted(m["weekly_minutes"] for m in metas_horas) == [300, 600]

    projeto = client.get("/api/v1/projects").json()[0]
    detalhe = client.get(f"/api/v1/projects/{projeto['id']}").json()
    assert detalhe["requirements"] == "Usar SQL" and detalhe["phase_id"] == fases["A"]["id"]
    posts = {p["title"]: p for p in client.get("/api/v1/posts").json()}
    assert posts["Terminei a semana 0"]["phase_id"] == fases["A"]["id"]
    assert posts["Meu projeto final"]["project_id"] == projeto["id"]
    vaga = client.get("/api/v1/jobs").json()[0]
    assert (vaga["priority"], vaga["min_semester"]) == ("first", 3)
    meta = client.get("/api/v1/goals").json()[0]
    assert (meta["kind"], meta["due_date"]) == ("manual", "2027-01-17")
    curso = client.get("/api/v1/courses").json()[0]
    assert (curso["role"], curso["hours"], curso["phase_id"]) == ("main", 120, fases["A"]["id"])


def test_previa_do_plano_nao_grava(client):
    assert client.post(URL, json={**PLANO, "dry_run": True}).status_code == 200
    assert client.get("/api/v1/planning/phases").json() == []
    assert client.get("/api/v1/posts").json() == []


def test_reimportar_plano_nao_duplica_nem_sobrescreve(client):
    client.post(URL, json=PLANO)
    fase = client.get("/api/v1/planning/phases").json()[0]
    client.patch(f"/api/v1/planning/phases/{fase['id']}", json={"name": "Editada"})

    resultado = client.post(URL, json=PLANO).json()
    assert resultado["created"] == contagem()
    assert resultado["skipped"] == contagem(phases=2, pipeline=3, hour_targets=2, posts=2, jobs=1, goals=1, projects=1, courses=1)
    assert client.get("/api/v1/planning/phases").json()[0]["name"] == "Editada"


def test_projeto_e_meta_com_mesmo_nome_sao_reaproveitados(client):
    client.post("/api/v1/projects", json={"name": "projeto FINAL"})
    client.post("/api/v1/goals", json={"title": "Concluir o CS50", "target_value": 5})
    resultado = client.post(URL, json=PLANO).json()
    assert resultado["created"]["projects"] == 0 and resultado["created"]["goals"] == 0
    assert len(client.get("/api/v1/projects").json()) == 1
    # O post é ligado ao projeto que já existia.
    projeto = client.get("/api/v1/projects").json()[0]
    post = next(p for p in client.get("/api/v1/posts").json() if p["title"] == "Meu projeto final")
    assert post["project_id"] == projeto["id"]


def test_referencias_desconhecidas_sao_recusadas_sem_gravar(client):
    assert client.post(URL, json={"pipeline": [{"key": "x", "pipeline": "book", "title": "X", "phase_key": "nada"}]}).status_code == 422
    assert client.post(URL, json={"posts": [{"key": "x", "title": "X", "kind": "short", "project": "Inexistente"}]}).status_code == 422
    assert client.get("/api/v1/planning/pipeline").json() == []
    assert client.get("/api/v1/posts").json() == []


def test_dois_itens_ativos_no_mesmo_pipeline_sao_recusados(client):
    pacote = {
        "pipeline": [
            {"key": "a", "pipeline": "book", "title": "A", "status": "active"},
            {"key": "b", "pipeline": "book", "title": "B", "status": "active"},
        ]
    }
    assert client.post(URL, json=pacote).status_code == 422
    assert client.get("/api/v1/planning/pipeline").json() == []


def test_estudo_livre_com_datas_e_recusado(client):
    pacote = {"pipeline": [{"key": "a", "pipeline": "free_study", "title": "A", "end_date": "2027-01-01"}]}
    assert client.post(URL, json=pacote).status_code == 422
