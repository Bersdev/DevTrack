"""Plano: fases (R3), pipelines (R2) e metas semanais de horas (R11)."""

API = "/api/v1/planning"


def criar(client, recurso, **dados):
    resposta = client.post(f"{API}/{recurso}", json=dados)
    assert resposta.status_code == 201, resposta.text
    return resposta.json()


# ---------- fases ----------


def test_fase_completa_com_duracao_calculada(client):
    fase = criar(
        client,
        "phases",
        number="A",
        name="CS50",
        start_date="2026-12-07",
        end_date="2027-01-17",
        objective="Base de computação",
        deliverable="Projeto final",
        done_when="Projeto final entregue",
    )
    assert fase["status"] == "not_started"
    assert fase["duration_days"] == 42

    client.patch(f"{API}/phases/{fase['id']}", json={"status": "in_progress", "end_date": "2027-01-10"})
    lida = client.get(f"{API}/phases").json()[0]
    assert lida["status"] == "in_progress"
    assert lida["duration_days"] == 35


def test_fase_nao_termina_antes_de_comecar(client):
    resposta = client.post(f"{API}/phases", json={"number": "B", "name": "X", "start_date": "2027-01-10", "end_date": "2027-01-01"})
    assert resposta.status_code == 422
    fase = criar(client, "phases", number="B", name="X", start_date="2027-01-10")
    assert client.patch(f"{API}/phases/{fase['id']}", json={"end_date": "2027-01-01"}).status_code == 422


def test_fases_ficam_na_ordem_e_podem_ser_reordenadas(client):
    a = criar(client, "phases", number="A", name="Primeira")
    b = criar(client, "phases", number="B", name="Segunda")
    client.patch(f"{API}/phases/{b['id']}", json={"position": 0})
    client.patch(f"{API}/phases/{a['id']}", json={"position": 1})
    assert [f["name"] for f in client.get(f"{API}/phases").json()] == ["Segunda", "Primeira"]


def test_excluir_fase_solta_o_que_estava_ligado_a_ela(client):
    fase = criar(client, "phases", number="A", name="Fase")
    item = criar(client, "pipeline", pipeline="technology", title="Git", phase_id=fase["id"])
    assert client.delete(f"{API}/phases/{fase['id']}").status_code == 204
    assert client.get(f"{API}/pipeline").json()[0]["id"] == item["id"]
    assert client.get(f"{API}/pipeline").json()[0]["phase_id"] is None


# ---------- pipelines ----------


def test_um_item_ativo_por_pipeline(client):
    git = criar(client, "pipeline", pipeline="technology", title="Git", status="active")
    sql = criar(client, "pipeline", pipeline="technology", title="SQL")
    criar(client, "pipeline", pipeline="book", title="Pro Git", status="active")  # outro pipeline: pode

    assert client.patch(f"{API}/pipeline/{sql['id']}", json={"status": "active"}).status_code == 422
    resposta = client.post(f"{API}/pipeline", json={"pipeline": "technology", "title": "Docker", "status": "active"})
    assert resposta.status_code == 422

    client.patch(f"{API}/pipeline/{git['id']}", json={"status": "done"})
    assert client.patch(f"{API}/pipeline/{sql['id']}", json={"status": "active"}).status_code == 200


def test_estudo_livre_nao_tem_meta_nem_cronograma(client):
    for extra in ({"deliverable": "10 testes"}, {"start_date": "2027-01-18"}, {"end_date": "2027-01-24"}):
        resposta = client.post(f"{API}/pipeline", json={"pipeline": "free_study", "title": "Rust", **extra})
        assert resposta.status_code == 422, extra
    item = criar(client, "pipeline", pipeline="free_study", title="Rust", notes="curiosidade")
    assert client.patch(f"{API}/pipeline/{item['id']}", json={"deliverable": "x"}).status_code == 422
    # Mudar para outro pipeline libera a meta.
    assert client.patch(f"{API}/pipeline/{item['id']}", json={"pipeline": "technology", "deliverable": "x"}).status_code == 200


def test_item_de_pipeline_completo_e_arquivavel(client):
    item = criar(
        client,
        "pipeline",
        pipeline="technology",
        title="Git, terminal Linux, Python com pytest",
        start_date="2027-01-18",
        end_date="2027-01-24",
        deliverable="10 testes passando",
    )
    assert item["status"] == "planned"
    assert item["archived"] is False
    client.patch(f"{API}/pipeline/{item['id']}", json={"archived": True})
    assert client.get(f"{API}/pipeline").json() == []
    assert len(client.get(f"{API}/pipeline", params={"archived": True}).json()) == 1


def test_pipeline_desconhecido_e_recusado(client):
    assert client.post(f"{API}/pipeline", json={"pipeline": "games", "title": "X"}).status_code == 422


# ---------- metas de horas ----------


def sessao(client, dia, minutos, atividade=None):
    resposta = client.post("/api/v1/study-sessions", json={"study_date": dia, "duration_minutes": minutos, "activity": atividade})
    assert resposta.status_code == 201, resposta.text
    return resposta.json()


def test_sessao_guarda_a_atividade(client):
    feita = sessao(client, "2026-11-23", 60, "CS50")
    assert feita["activity"] == "CS50"
    client.patch(f"/api/v1/study-sessions/{feita['id']}", json={"activity": "Livro"})
    assert client.get("/api/v1/study-sessions").json()[0]["activity"] == "Livro"


def test_metas_em_duas_etapas_comparadas_com_as_sessoes(client):
    criar(client, "hour-targets", activity="CS50", weekly_minutes=32 * 60, end_date="2027-01-17")
    criar(client, "hour-targets", activity="CS50", weekly_minutes=0, start_date="2027-01-18")
    criar(client, "hour-targets", activity="Tecnologia", weekly_minutes=0, end_date="2027-01-17")
    criar(client, "hour-targets", activity="Tecnologia", weekly_minutes=18 * 60, start_date="2027-01-18")
    criar(client, "hour-targets", activity="Livro", weekly_minutes=60)

    sessao(client, "2026-11-23", 120, "CS50")
    sessao(client, "2026-11-29", 90, "cs50")  # domingo: mesma semana; sem diferenciar maiúsculas
    sessao(client, "2026-11-30", 500, "CS50")  # semana seguinte
    sessao(client, "2026-11-24", 30)  # sem atividade

    semana = client.get(f"{API}/hours", params={"week_start": "2026-11-23"}).json()
    assert semana["week_end"] == "2026-11-29"
    linhas = {linha["activity"]: linha for linha in semana["rows"]}
    assert linhas["CS50"] == {"activity": "CS50", "target_minutes": 1920, "logged_minutes": 210}
    assert linhas["Livro"]["target_minutes"] == 60
    assert "Tecnologia" not in linhas  # meta zero e nada registrado
    assert semana["unassigned_minutes"] == 30
    assert semana["total_target_minutes"] == 1980
    assert semana["total_logged_minutes"] == 240

    depois = client.get(f"{API}/hours", params={"week_start": "2027-01-18"}).json()
    linhas = {linha["activity"]: linha["target_minutes"] for linha in depois["rows"]}
    assert linhas == {"Tecnologia": 1080, "Livro": 60}


def test_semana_das_horas_comeca_na_segunda(client):
    assert client.get(f"{API}/hours", params={"week_start": "2026-12-08"}).status_code == 422


def test_meta_de_horas_valida_os_limites(client):
    assert client.post(f"{API}/hour-targets", json={"activity": "CS50", "weekly_minutes": -1}).status_code == 422
    assert client.post(f"{API}/hour-targets", json={"activity": "CS50", "weekly_minutes": 7 * 24 * 60 + 1}).status_code == 422
    resposta = client.post(f"{API}/hour-targets", json={"activity": "CS50", "weekly_minutes": 60, "start_date": "2027-02-01", "end_date": "2027-01-01"})
    assert resposta.status_code == 422


# ---------- isolamento ----------


def test_dados_do_plano_sao_de_cada_pessoa(client, other_client):
    fase = criar(client, "phases", number="A", name="Minha")
    item = criar(client, "pipeline", pipeline="book", title="Meu livro")
    meta = criar(client, "hour-targets", activity="Livro", weekly_minutes=60)

    assert other_client.get(f"{API}/phases").json() == []
    assert other_client.get(f"{API}/pipeline").json() == []
    assert other_client.get(f"{API}/hour-targets").json() == []
    for caminho in (f"phases/{fase['id']}", f"pipeline/{item['id']}", f"hour-targets/{meta['id']}"):
        assert other_client.patch(f"{API}/{caminho}", json={}).status_code == 404
        assert other_client.delete(f"{API}/{caminho}").status_code == 404
    # Ligar um item a uma fase de outra pessoa também é recusado.
    resposta = other_client.post(f"{API}/pipeline", json={"pipeline": "book", "title": "X", "phase_id": fase["id"]})
    assert resposta.status_code == 404


def test_plano_exige_login(anonymous):
    for recurso in ("phases", "pipeline", "hour-targets", "hours"):
        assert anonymous.get(f"{API}/{recurso}").status_code == 401
