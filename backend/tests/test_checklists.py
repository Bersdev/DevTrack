SEMANA = "week:2026-12-07"


def criar(client, scope=SEMANA, text="Salvar links"):
    resposta = client.post("/api/v1/checklist", json={"scope": scope, "text": text})
    assert resposta.status_code == 201, resposta.text
    return resposta.json()


def listar(client, scope=SEMANA):
    return client.get("/api/v1/checklist", params={"scope": scope}).json()


def test_marca_desmarca_edita_e_exclui(client):
    item = criar(client)
    assert item["done"] is False
    url = f"/api/v1/checklist/{item['id']}"
    assert client.patch(url, json={"done": True}).json()["done"] is True
    assert client.patch(url, json={"done": False, "text": "Novo texto"}).json()["text"] == "Novo texto"
    assert client.delete(url).status_code == 204
    assert listar(client) == []


def test_cada_escopo_tem_a_sua_lista_em_ordem(client):
    criar(client, text="a")
    criar(client, text="b")
    criar(client, scope="week:2026-12-14", text="c")
    assert [i["text"] for i in listar(client)] == ["a", "b"]


def test_a_semana_precisa_ser_uma_segunda_feira(client):
    resposta = client.post("/api/v1/checklist", json={"scope": "week:2026-12-08", "text": "x"})
    assert resposta.status_code == 422


def test_escopo_desconhecido_e_recusado(client):
    for scope in ("qualquer:1", "note:abc", "week:ontem", "note"):
        assert client.post("/api/v1/checklist", json={"scope": scope, "text": "x"}).status_code == 422, scope


def test_checklist_de_nota_exige_que_a_nota_seja_sua(client, other_client):
    nota = client.post("/api/v1/notes", json={"title": "N"}).json()
    scope = f"note:{nota['id']}"
    criar(client, scope=scope)
    assert other_client.post("/api/v1/checklist", json={"scope": scope, "text": "x"}).status_code == 404
    assert listar(other_client, scope) == []


def test_excluir_a_nota_apaga_o_checklist_dela(client):
    nota = client.post("/api/v1/notes", json={"title": "N"}).json()
    scope = f"note:{nota['id']}"
    criar(client, scope=scope)
    client.delete(f"/api/v1/notes/{nota['id']}")
    assert listar(client, scope) == []


def test_isolamento_entre_pessoas(client, other_client):
    item = criar(client)
    assert listar(other_client) == []
    assert other_client.patch(f"/api/v1/checklist/{item['id']}", json={"done": True}).status_code == 404
