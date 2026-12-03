"""Resumo do Início (R1) e calendário: tudo calculado a partir dos dados da pessoa."""

from datetime import timedelta

from app.core.dates import local_today

API = "/api/v1"
HOJE = local_today("America/Sao_Paulo")
ONTEM = (HOJE - timedelta(days=1)).isoformat()
AMANHA = (HOJE + timedelta(days=1)).isoformat()
SEGUNDA = (HOJE - timedelta(days=HOJE.weekday())).isoformat()


def criar(client, caminho, **dados):
    resposta = client.post(f"{API}/{caminho}", json=dados)
    assert resposta.status_code == 201, resposta.text
    return resposta.json()


def overview(client):
    resposta = client.get(f"{API}/planning/overview")
    assert resposta.status_code == 200, resposta.text
    return resposta.json()


def test_overview_de_conta_vazia(client):
    dados = overview(client)
    assert dados["today"] == HOJE.isoformat()
    assert dados["goals"] == []
    assert dados["today_plan"] == {"items": [], "planned_minutes": 0, "done_minutes": 0, "logged_minutes": 0}
    assert dados["week"]["hours"]["week_start"] == SEGUNDA
    assert dados["week"]["checklist"] == {"items": [], "done": 0, "total": 0}
    assert all(lista == [] for lista in dados["overdue"].values())
    assert dados["progress"] == {"phases_done": 0, "phases_total": 0, "course_weeks_done": 0, "course_weeks_total": 0}


def test_overview_hoje_e_semana(client):
    criar(client, "goals", title="Terminar o CS50", target_value=10)
    concluida = criar(client, "goals", title="Velha", target_value=1)
    client.patch(f"{API}/goals/{concluida['id']}", json={"completed": True})
    criar(client, "schedule", date=HOJE.isoformat(), title="Aula 3", planned_minutes=60)
    criar(client, "schedule", date=AMANHA, title="Aula 4", planned_minutes=30)
    criar(client, "study-sessions", study_date=HOJE.isoformat(), duration_minutes=45, activity="CS50")
    item = criar(client, "checklist", scope=f"week:{SEGUNDA}", text="Postar no LinkedIn")
    criar(client, "checklist", scope=f"week:{SEGUNDA}", text="Revisar")
    client.patch(f"{API}/checklist/{item['id']}", json={"done": True})

    dados = overview(client)
    assert [g["title"] for g in dados["goals"]] == ["Terminar o CS50"]
    assert [i["title"] for i in dados["today_plan"]["items"]] == ["Aula 3"]
    assert dados["today_plan"]["planned_minutes"] == 60
    assert dados["today_plan"]["logged_minutes"] == 45
    assert dados["week"]["hours"]["total_logged_minutes"] == 45
    assert (dados["week"]["checklist"]["done"], dados["week"]["checklist"]["total"]) == (1, 2)


def test_overview_atrasados(client):
    criar(client, "tasks", title="Atrasada", due_date=ONTEM)
    feita = criar(client, "tasks", title="Feita", due_date=ONTEM)
    client.patch(f"{API}/tasks/{feita['id']}", json={"status": "done"})
    criar(client, "tasks", title="Futura", due_date=AMANHA)

    criar(client, "planning/phases", number="A", name="Fase vencida", end_date=ONTEM)
    criar(client, "planning/phases", number="B", name="Fase pronta", end_date=ONTEM, status="done")
    criar(client, "planning/pipeline", pipeline="book", title="Livro vencido", end_date=ONTEM)
    criar(client, "posts", title="Post esquecido", kind="short", planned_date=ONTEM)
    criar(client, "posts", title="Post publicado", kind="short", planned_date=ONTEM, status="published")
    curso = criar(client, "courses", title="CS50")
    criar(client, f"courses/{curso['id']}/weeks", label="Semana 0", study_date=ONTEM)
    criar(client, f"courses/{curso['id']}/weeks", label="Semana 1", study_date=ONTEM, status="done")

    atrasados = overview(client)["overdue"]
    assert [t["title"] for t in atrasados["tasks"]] == ["Atrasada"]
    assert [f["name"] for f in atrasados["phases"]] == ["Fase vencida"]
    assert [i["title"] for i in atrasados["pipeline"]] == ["Livro vencido"]
    assert [p["title"] for p in atrasados["posts"]] == ["Post esquecido"]
    assert [(s["label"], s["course_title"]) for s in atrasados["course_weeks"]] == [("Semana 0", "CS50")]


def test_overview_progresso_geral(client):
    criar(client, "planning/phases", number="A", name="A", status="done")
    criar(client, "planning/phases", number="B", name="B")
    curso = criar(client, "courses", title="CS50")
    criar(client, f"courses/{curso['id']}/weeks", label="0", status="done")
    criar(client, f"courses/{curso['id']}/weeks", label="1")
    criar(client, f"courses/{curso['id']}/weeks", label="2")
    assert overview(client)["progress"] == {"phases_done": 1, "phases_total": 2, "course_weeks_done": 1, "course_weeks_total": 3}


def test_overview_isola_contas(client, other_client):
    criar(other_client, "tasks", title="Da Bia", due_date=ONTEM)
    criar(other_client, "planning/phases", number="A", name="Da Bia")
    dados = overview(client)
    assert dados["overdue"]["tasks"] == []
    assert dados["progress"]["phases_total"] == 0


# ---------- calendário ----------


def calendario(client, inicio, fim):
    return client.get(f"{API}/planning/calendar", params={"start": inicio, "end": fim})


def test_calendario_reune_os_eventos_do_periodo(client):
    criar(client, "planning/phases", number="A", name="CS50", start_date="2027-01-01", end_date="2027-02-10")
    criar(client, "planning/pipeline", pipeline="book", title="Livro", start_date="2027-01-05", end_date="2027-01-20")
    criar(client, "posts", title="Post", kind="short", planned_date="2027-01-17")
    criar(client, "tasks", title="Tarefa", due_date="2027-01-09")
    criar(client, "tasks", title="Fora", due_date="2027-03-01")
    curso = criar(client, "courses", title="CS50x")
    criar(client, f"courses/{curso['id']}/weeks", label="Semana 2", study_date="2027-01-12")

    resposta = calendario(client, "2027-01-01", "2027-01-31")
    assert resposta.status_code == 200, resposta.text
    eventos = {(e["kind"], e["title"]): e for e in resposta.json()}
    assert set(eventos) == {
        ("phase", "CS50"),
        ("pipeline", "Livro"),
        ("post", "Post"),
        ("task", "Tarefa"),
        ("course_week", "CS50x · Semana 2"),
    }
    assert eventos[("phase", "CS50")]["start"] == "2027-01-01"
    assert eventos[("phase", "CS50")]["end"] == "2027-02-10"
    assert eventos[("task", "Tarefa")]["start"] == eventos[("task", "Tarefa")]["end"] == "2027-01-09"
    assert eventos[("task", "Tarefa")]["done"] is False


def test_calendario_valida_o_periodo(client):
    assert calendario(client, "2027-02-01", "2027-01-01").status_code == 422
    assert calendario(client, "2027-01-01", "2028-06-01").status_code == 422


def test_calendario_isola_contas(client, other_client):
    criar(other_client, "tasks", title="Da Bia", due_date="2027-01-09")
    assert calendario(client, "2027-01-01", "2027-01-31").json() == []
