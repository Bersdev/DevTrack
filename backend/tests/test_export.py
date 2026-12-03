"""Exportar todos os dados da conta em JSON (R12)."""

API = "/api/v1"


def criar(client, caminho, **dados):
    resposta = client.post(f"{API}/{caminho}", json=dados)
    assert resposta.status_code == 201, resposta.text
    return resposta.json()


def test_exportar_exige_login(anonymous):
    assert anonymous.get(f"{API}/export").status_code == 401


def test_exportar_traz_os_dados_da_pessoa(client):
    projeto = criar(client, "projects", name="DevTrack", technologies=["Python"])
    criar(client, "posts", title="Post", kind="project", project_id=projeto["id"])
    criar(client, "planning/phases", number="A", name="CS50")

    resposta = client.get(f"{API}/export")
    assert resposta.status_code == 200
    assert "attachment" in resposta.headers["content-disposition"]
    dados = resposta.json()

    assert dados["version"] == 1
    assert dados["user"]["email"] == "ana@exemplo.com"
    tabelas = dados["tables"]
    assert [p["name"] for p in tabelas["projects"]] == ["DevTrack"]
    assert [p["title"] for p in tabelas["posts"]] == ["Post"]
    assert [f["name"] for f in tabelas["phases"]] == ["CS50"]
    # Tabelas de ligação (sem user_id próprio) vêm pelo dono do lado principal.
    assert len(tabelas["project_technologies"]) == 1


def test_exportar_nunca_traz_senha_tokens_nem_limites(client):
    dados = client.get(f"{API}/export").json()
    texto = str(dados)
    assert "password_hash" not in texto
    for proibida in ("user_sessions", "password_reset_tokens", "rate_limit_events", "users"):
        assert proibida not in dados["tables"]


def test_exportar_isola_contas(client, other_client):
    criar(client, "projects", name="Da Ana")
    criar(other_client, "projects", name="Da Bia", technologies=["Go"])
    dados = client.get(f"{API}/export").json()
    assert [p["name"] for p in dados["tables"]["projects"]] == ["Da Ana"]
    assert dados["tables"]["project_technologies"] == []
    assert all(t["name"] != "Go" for t in dados["tables"]["technologies"])
