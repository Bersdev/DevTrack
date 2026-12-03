def curso(client, title="Curso de exemplo"):
    return client.post("/api/v1/courses", json={"title": title}).json()


def semana(client, course_id, **dados):
    resposta = client.post(f"/api/v1/courses/{course_id}/weeks", json={"label": "Semana 1", **dados})
    assert resposta.status_code == 201, resposta.text
    return resposta.json()


def test_semana_comeca_sem_nada_marcado(client):
    item = semana(client, curso(client)["id"])
    assert item["status"] == "pending"
    assert (item["lecture_done"], item["pset_done"], item["reviewed"]) == (False, False, False)
    assert item["study_date"] is None


def test_as_tres_marcacoes_sao_independentes(client):
    item = semana(client, curso(client)["id"])
    url = f"/api/v1/weeks/{item['id']}"
    marcada = client.patch(url, json={"lecture_done": True}).json()
    assert (marcada["lecture_done"], marcada["pset_done"], marcada["reviewed"]) == (True, False, False)
    # Marcar algo em uma semana não iniciada a coloca em andamento; concluir é decisão da pessoa.
    assert marcada["status"] == "in_progress"
    completa = client.patch(url, json={"pset_done": True, "reviewed": True}).json()
    assert completa["status"] == "in_progress"
    assert client.patch(url, json={"status": "done"}).json()["status"] == "done"
    desmarcada = client.patch(url, json={"pset_done": False}).json()
    assert desmarcada["pset_done"] is False and desmarcada["status"] == "done"


def test_data_de_estudo_pode_ser_definida_e_apagada(client):
    item = semana(client, curso(client)["id"], study_date="2026-12-07")
    assert item["study_date"] == "2026-12-07"
    assert client.patch(f"/api/v1/weeks/{item['id']}", json={"study_date": None}).json()["study_date"] is None


def test_lista_em_ordem_e_permite_reordenar(client):
    course_id = curso(client)["id"]
    a = semana(client, course_id, label="A")
    semana(client, course_id, label="B")
    client.patch(f"/api/v1/weeks/{a['id']}", json={"position": 99})
    assert [w["label"] for w in client.get(f"/api/v1/courses/{course_id}/weeks").json()] == ["B", "A"]


def test_semana_liga_a_uma_nota_propria(client, other_client):
    course_id = curso(client)["id"]
    nota = client.post("/api/v1/notes", json={"title": "N"}).json()
    item = semana(client, course_id, note_id=nota["id"])
    assert item["note_id"] == nota["id"]
    alheia = other_client.post("/api/v1/notes", json={"title": "N"}).json()
    assert client.patch(f"/api/v1/weeks/{item['id']}", json={"note_id": alheia["id"]}).status_code == 404
    client.delete(f"/api/v1/notes/{nota['id']}")
    assert client.get(f"/api/v1/courses/{course_id}/weeks").json()[0]["note_id"] is None


def test_excluir_curso_apaga_as_semanas(client):
    course_id = curso(client)["id"]
    item = semana(client, course_id)
    client.delete(f"/api/v1/courses/{course_id}")
    assert client.patch(f"/api/v1/weeks/{item['id']}", json={"reviewed": True}).status_code == 404


def test_isolamento_entre_pessoas(client, other_client):
    course_id = curso(client)["id"]
    item = semana(client, course_id)
    assert other_client.get(f"/api/v1/courses/{course_id}/weeks").status_code == 404
    assert other_client.post(f"/api/v1/courses/{course_id}/weeks", json={"label": "x"}).status_code == 404
    assert other_client.patch(f"/api/v1/weeks/{item['id']}", json={"reviewed": True}).status_code == 404
    assert other_client.delete(f"/api/v1/weeks/{item['id']}").status_code == 404
