"""Posts do LinkedIn (R9), vagas (R10) e os campos novos de cursos (R7) e projetos (R8)."""

API = "/api/v1"


def criar(client, caminho, **dados):
    resposta = client.post(f"{API}/{caminho}", json=dados)
    assert resposta.status_code == 201, resposta.text
    return resposta.json()


# ---------- posts ----------


def test_post_completo_ligado_a_projeto_e_fase(client):
    projeto = criar(client, "projects", name="DevTrack")
    fase = criar(client, "planning/phases", number="A", name="CS50")
    post = criar(
        client,
        "posts",
        title="Terminei o CS50",
        kind="project",
        planned_date="2027-01-17",
        project_id=projeto["id"],
        phase_id=fase["id"],
        body="rascunho do texto",
    )
    assert post["status"] == "planned"
    assert post["url"] is None

    client.patch(f"{API}/posts/{post['id']}", json={"status": "published", "url": "https://www.linkedin.com/posts/x"})
    lido = client.get(f"{API}/posts").json()[0]
    assert lido["status"] == "published"
    assert lido["project_id"] == projeto["id"]

    # O projeto mostra os posts relacionados.
    detalhe = client.get(f"{API}/projects/{projeto['id']}").json()
    assert [p["title"] for p in detalhe["posts"]] == ["Terminei o CS50"]


def test_post_recusa_tipo_status_e_link_invalidos(client):
    assert client.post(f"{API}/posts", json={"title": "X", "kind": "thread"}).status_code == 422
    assert client.post(f"{API}/posts", json={"title": "X", "kind": "short", "status": "viral"}).status_code == 422
    assert client.post(f"{API}/posts", json={"title": "X", "kind": "short", "url": "javascript:alert(1)"}).status_code == 422


def test_excluir_projeto_solta_o_post(client):
    projeto = criar(client, "projects", name="P")
    post = criar(client, "posts", title="Post", kind="project", project_id=projeto["id"])
    assert client.delete(f"{API}/projects/{projeto['id']}").status_code == 204
    assert client.get(f"{API}/posts").json()[0]["id"] == post["id"]
    assert client.get(f"{API}/posts").json()[0]["project_id"] is None


def test_post_arquivado_sai_da_lista(client):
    post = criar(client, "posts", title="Post", kind="short")
    client.patch(f"{API}/posts/{post['id']}", json={"archived": True})
    assert client.get(f"{API}/posts").json() == []
    assert len(client.get(f"{API}/posts", params={"archived": True}).json()) == 1


# ---------- vagas ----------


def test_vaga_completa(client):
    vaga = criar(
        client,
        "jobs",
        company="Empresa X",
        role="Estágio em desenvolvimento",
        priority="first",
        url="https://exemplo.com/vaga",
        min_semester=2,
        notes="Python e SQL",
    )
    assert vaga["status"] == "not_applied"
    assert vaga["status_date"] is None

    client.patch(f"{API}/jobs/{vaga['id']}", json={"status": "applied", "status_date": "2027-01-20"})
    lida = client.get(f"{API}/jobs").json()[0]
    assert (lida["status"], lida["status_date"]) == ("applied", "2027-01-20")


def test_vaga_valida_prioridade_e_semestre(client):
    base = {"company": "X", "role": "Estágio"}
    assert client.post(f"{API}/jobs", json={**base, "priority": "urgent"}).status_code == 422
    assert client.post(f"{API}/jobs", json={**base, "min_semester": 0}).status_code == 422
    assert client.post(f"{API}/jobs", json={**base, "min_semester": 13}).status_code == 422


# ---------- cursos e projetos ----------


def test_curso_com_papel_custo_idioma_horas_e_fase(client):
    fase = criar(client, "planning/phases", number="A", name="CS50")
    curso = criar(
        client,
        "courses",
        title="CS50x",
        provider="Harvard",
        role="main",
        cost="Gratuito",
        language="Inglês",
        hours=100,
        why_watch="Base de computação",
        phase_id=fase["id"],
    )
    assert (curso["role"], curso["cost"], curso["language"], curso["hours"]) == ("main", "Gratuito", "Inglês", 100)
    assert curso["phase_id"] == fase["id"]
    client.patch(f"{API}/courses/{curso['id']}", json={"role": "optional", "hours": None})
    lido = client.get(f"{API}/courses/{curso['id']}").json()
    assert (lido["role"], lido["hours"]) == ("optional", None)
    assert client.post(f"{API}/courses", json={"title": "Y", "role": "maybe"}).status_code == 422


def test_projeto_com_requisitos_e_fase(client):
    fase = criar(client, "planning/phases", number="I", name="Projeto")
    projeto = criar(client, "projects", name="DevTrack", requirements="- API\n- Testes", phase_id=fase["id"])
    assert projeto["requirements"] == "- API\n- Testes"
    assert projeto["phase_id"] == fase["id"]
    # Excluir a fase deixa o projeto sem fase.
    client.delete(f"{API}/planning/phases/{fase['id']}")
    assert client.get(f"{API}/projects/{projeto['id']}").json()["phase_id"] is None


# ---------- isolamento ----------


def test_posts_e_vagas_sao_de_cada_pessoa(client, other_client):
    post = criar(client, "posts", title="Meu post", kind="short")
    vaga = criar(client, "jobs", company="X", role="Estágio")
    projeto = criar(client, "projects", name="Meu projeto")
    fase = criar(client, "planning/phases", number="A", name="Minha")

    assert other_client.get(f"{API}/posts").json() == []
    assert other_client.get(f"{API}/jobs").json() == []
    for caminho in (f"posts/{post['id']}", f"jobs/{vaga['id']}"):
        assert other_client.patch(f"{API}/{caminho}", json={}).status_code == 404
        assert other_client.delete(f"{API}/{caminho}").status_code == 404
    # Ligar a um projeto ou fase de outra pessoa é recusado.
    assert other_client.post(f"{API}/posts", json={"title": "X", "kind": "short", "project_id": projeto["id"]}).status_code == 404
    assert other_client.post(f"{API}/posts", json={"title": "X", "kind": "short", "phase_id": fase["id"]}).status_code == 404
    assert other_client.post(f"{API}/courses", json={"title": "X", "phase_id": fase["id"]}).status_code == 404
    assert other_client.post(f"{API}/projects", json={"name": "X", "phase_id": fase["id"]}).status_code == 404


def test_excluir_conta_com_tudo_ligado_a_fases(client):
    from tests.conftest import PASSWORD

    fase = criar(client, "planning/phases", number="A", name="Fase")
    projeto = criar(client, "projects", name="P", phase_id=fase["id"])
    criar(client, "courses", title="C", phase_id=fase["id"])
    criar(client, "posts", title="Post", kind="project", project_id=projeto["id"], phase_id=fase["id"])
    criar(client, "planning/pipeline", pipeline="project", title="Item", phase_id=fase["id"])
    assert client.request("DELETE", f"{API}/users/me", json={"password": PASSWORD}).status_code == 204
