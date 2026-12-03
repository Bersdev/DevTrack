def criar(client, **dados):
    resposta = client.post("/api/v1/notes", json={"title": "Nota", **dados})
    assert resposta.status_code == 201, resposta.text
    return resposta.json()


def test_cria_edita_e_le_uma_nota_com_markdown(client):
    nota = criar(client, title="Ponteiros", body="# Ponteiros\n\n- [ ] revisar")
    assert nota["parent_id"] is None
    assert nota["archived"] is False

    client.patch(f"/api/v1/notes/{nota['id']}", json={"body": "- [x] revisar"})
    assert client.get(f"/api/v1/notes/{nota['id']}").json()["body"] == "- [x] revisar"


def test_subpaginas_e_ordem(client):
    pai = criar(client, title="Caderno")
    primeira = criar(client, title="Semana A", parent_id=pai["id"])
    segunda = criar(client, title="Semana B", parent_id=pai["id"])
    assert segunda["position"] > primeira["position"]

    client.patch(f"/api/v1/notes/{segunda['id']}", json={"position": 0})
    client.patch(f"/api/v1/notes/{primeira['id']}", json={"position": 1})
    filhas = [n["title"] for n in client.get("/api/v1/notes").json() if n["parent_id"] == pai["id"]]
    assert filhas == ["Semana B", "Semana A"]


def test_a_lista_nao_traz_o_corpo(client):
    criar(client, body="texto longo")
    assert "body" not in client.get("/api/v1/notes").json()[0]


def test_nao_permite_ciclo_de_subpaginas(client):
    avo = criar(client, title="Avó")
    mae = criar(client, title="Mãe", parent_id=avo["id"])
    for destino in (avo["id"], mae["id"]):
        resposta = client.patch(f"/api/v1/notes/{avo['id']}", json={"parent_id": destino})
        assert resposta.status_code == 422


def test_busca_no_titulo_e_no_corpo_sem_diferenciar_acento(client):
    criar(client, title="Recursão", body="caso base")
    criar(client, title="Outra", body="alocação de MEMÓRIA")
    assert [n["title"] for n in client.get("/api/v1/notes", params={"q": "recursao"}).json()] == ["Recursão"]
    achadas = client.get("/api/v1/notes", params={"q": "memoria"}).json()
    assert [n["title"] for n in achadas] == ["Outra"]
    assert "MEMÓRIA" in achadas[0]["snippet"]


def test_arquivar_esconde_da_lista_e_restaurar_devolve(client):
    nota = criar(client)
    client.patch(f"/api/v1/notes/{nota['id']}", json={"archived": True})
    assert client.get("/api/v1/notes").json() == []
    assert len(client.get("/api/v1/notes", params={"archived": True}).json()) == 1
    client.patch(f"/api/v1/notes/{nota['id']}", json={"archived": False})
    assert len(client.get("/api/v1/notes").json()) == 1


def test_excluir_a_pagina_mae_mantem_as_subpaginas(client):
    mae = criar(client, title="Mãe")
    filha = criar(client, title="Filha", parent_id=mae["id"])
    assert client.delete(f"/api/v1/notes/{mae['id']}").status_code == 204
    assert client.get(f"/api/v1/notes/{filha['id']}").json()["parent_id"] is None


def test_uma_pessoa_nao_acessa_notas_de_outra(client, other_client):
    nota = criar(client)
    assert other_client.get("/api/v1/notes").json() == []
    assert other_client.get(f"/api/v1/notes/{nota['id']}").status_code == 404
    assert other_client.patch(f"/api/v1/notes/{nota['id']}", json={"title": "x"}).status_code == 404
    assert other_client.delete(f"/api/v1/notes/{nota['id']}").status_code == 404
    assert other_client.post("/api/v1/notes", json={"title": "x", "parent_id": nota["id"]}).status_code == 404


def test_ciclo_ja_gravado_no_banco_nao_trava_a_api(client, db):
    from app.modules.notes.models import Note

    a = client.post("/api/v1/notes", json={"title": "A"}).json()
    b = client.post("/api/v1/notes", json={"title": "B", "parent_id": a["id"]}).json()
    c = client.post("/api/v1/notes", json={"title": "C"}).json()
    # Dado ruim gravado direto no banco: A dentro de B, e B dentro de A.
    db.get(Note, a["id"]).parent_id = b["id"]
    db.commit()
    assert client.patch(f"/api/v1/notes/{c['id']}", json={"parent_id": a["id"]}).status_code == 422
