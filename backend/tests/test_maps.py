"""Mapas no estilo roadmap.sh: importar o JSON deles, gerar de um texto em tópicos e acompanhar o progresso."""

import json

import pytest

MAPS = "/api/v1/maps"
PATHS = "/api/v1/learning-paths"


def _no(id, tipo, x, y, rotulo="", w=200, h=48, **dados):
    return {
        "id": id,
        "type": tipo,
        "position": {"x": x, "y": y},
        "positionAbsolute": {"x": x, "y": y},
        "width": w,
        "height": h,
        "data": {"label": rotulo, "style": {"fontSize": 17}, **dados},
    }


def _aresta(origem, destino, tracejada=False, cor="#2b78e4"):
    return {
        "id": f"e-{origem}-{destino}",
        "source": origem,
        "target": destino,
        "sourceHandle": "x2",
        "targetHandle": "w2",
        "style": {"strokeDasharray": "0.8 8" if tracejada else "0", "strokeWidth": 3.5, "stroke": cor},
        "data": {"edgeStyle": "dashed" if tracejada else "solid"},
    }


def roadmapsh(**extra):
    base = {
        "title": {"card": "Python", "page": "Python Developer"},
        "nodes": [
            _no("t1", "topic", 0, 0, "Sintaxe básica"),
            _no("t2", "topic", 0, 150, "Estruturas de dados"),
            _no("s1", "subtopic", -300, 0, "Variáveis"),
            _no("s2", "subtopic", 300, 0, "Operadores"),
            _no("b1", "button", 400, 400, "Backend", href="https://roadmap.sh/backend", backgroundColor="#4136D4", color="#FFFFFF"),
            _no("l1", "linksgroup", -400, 300, "Relacionados", links=[{"id": "1", "label": "DevOps", "url": "https://roadmap.sh/devops"}]),
            _no("v1", "vertical", 100, 200, "vertical node", h=120, w=2),
        ],
        "edges": [_aresta("t1", "t2"), _aresta("t1", "s1", True), _aresta("t1", "s2", True)],
    }
    base.update(extra)
    return base


def _importar(client, conteudo, **campos):
    corpo = conteudo if isinstance(conteudo, str) else json.dumps(conteudo)
    return client.post(f"{MAPS}/import", json={"content": corpo, **campos})


def _mapa(client, conteudo=None, **campos):
    resposta = _importar(client, conteudo or roadmapsh(), **campos)
    assert resposta.status_code == 201, resposta.text
    return resposta.json()


# ---------- JSON do roadmap.sh ----------


def test_importa_o_json_do_roadmapsh_com_posicoes_e_tipos(client):
    mapa = _mapa(client)
    assert mapa["title"] == "Python Developer" and mapa["source"] == "roadmapsh"
    nos = {n["id"]: n for n in mapa["graph"]["nodes"]}
    assert nos["t1"]["type"] == "topic" and nos["t1"]["label"] == "Sintaxe básica"
    assert (nos["s1"]["x"], nos["s1"]["y"], nos["s1"]["width"], nos["s1"]["height"]) == (-300, 0, 200, 48)
    assert nos["b1"]["href"] == "https://roadmap.sh/backend" and nos["b1"]["bg"] == "#4136D4" and nos["b1"]["color"] == "#FFFFFF"
    assert nos["l1"]["links"] == [{"label": "DevOps", "url": "https://roadmap.sh/devops"}]
    assert {e["dashed"] for e in mapa["graph"]["edges"]} == {True, False}


def test_usa_position_e_ignora_a_posicao_absoluta_desatualizada(client):
    # No arquivo real do roadmap.sh, positionAbsolute fica desatualizado; o desenho deles usa position.
    no = _no("t1", "topic", 10, 20, "A")
    no["positionAbsolute"] = {"x": 500, "y": 700}
    mapa = _mapa(client, roadmapsh(nodes=[no], edges=[]))
    assert (mapa["graph"]["nodes"][0]["x"], mapa["graph"]["nodes"][0]["y"]) == (10, 20)


def test_sem_position_usa_a_posicao_absoluta(client):
    no = _no("t1", "topic", 10, 20, "A")
    del no["position"]
    no["positionAbsolute"] = {"x": 500, "y": 700}
    mapa = _mapa(client, roadmapsh(nodes=[no], edges=[]))
    assert (mapa["graph"]["nodes"][0]["x"], mapa["graph"]["nodes"][0]["y"]) == (500, 700)


def test_titulo_informado_vale_mais_que_o_do_arquivo(client):
    assert _mapa(client, title="Meu Python")["title"] == "Meu Python"


def test_descarta_tipos_desconhecidos_e_ligacoes_quebradas(client):
    dados = roadmapsh()
    dados["nodes"].append(_no("x1", "script", 0, 0, "<script>alert(1)</script>"))
    dados["edges"].append(_aresta("t1", "nao-existe"))
    mapa = _mapa(client, dados)
    assert "x1" not in {n["id"] for n in mapa["graph"]["nodes"]}
    assert all(e["target"] != "nao-existe" for e in mapa["graph"]["edges"])


def test_cores_e_links_perigosos_sao_neutralizados(client):
    dados = roadmapsh()
    dados["nodes"][0]["data"]["style"] = {"backgroundColor": "url(javascript:alert(1))", "borderColor": "red;x:y"}
    dados["nodes"][4]["data"]["href"] = "javascript:alert(1)"
    dados["nodes"][5]["data"]["links"] = [{"label": "ruim", "url": "javascript:alert(1)"}, {"label": "bom", "url": "https://x.com"}]
    nos = {n["id"]: n for n in _mapa(client, dados)["graph"]["nodes"]}
    assert nos["t1"]["bg"] is None and nos["t1"]["border"] is None
    assert nos["b1"]["href"] is None
    assert nos["l1"]["links"] == [{"label": "bom", "url": "https://x.com"}]


def test_limites_e_entradas_invalidas(client):
    assert _importar(client, "isto não é json {").status_code == 422
    assert _importar(client, {"nodes": [], "edges": []}).status_code == 422
    assert _importar(client, {"foo": 1}).status_code == 422
    muitos = roadmapsh(nodes=[_no(f"n{i}", "topic", i, i, "t") for i in range(1600)], edges=[])
    assert _importar(client, muitos).status_code == 422
    assert client.post(f"{MAPS}/import", json={"content": "x" * 2_100_000}).status_code == 422


def test_rotulos_longos_sao_cortados_e_coordenadas_absurdas_recusadas(client):
    dados = roadmapsh()
    dados["nodes"][0]["data"]["label"] = "a" * 500
    assert len(_mapa(client, dados)["graph"]["nodes"][0]["label"]) <= 200
    ruim = roadmapsh()
    ruim["nodes"][0]["position"] = {"x": 10**12, "y": 0}
    assert _importar(client, ruim).status_code == 422


# ---------- texto em tópicos ----------

OUTLINE = """# Back-end com Python
## Fundamentos
- Variáveis
- Funções
- Listas
## Web
- HTTP
- FastAPI
## Deploy
"""


def test_texto_em_topicos_gera_o_mapa_no_estilo_roadmapsh(client):
    mapa = _mapa(client, OUTLINE)
    assert mapa["title"] == "Back-end com Python" and mapa["source"] == "outline"
    nos = mapa["graph"]["nodes"]
    topicos = [n for n in nos if n["type"] == "topic"]
    subs = [n for n in nos if n["type"] == "subtopic"]
    assert [t["label"] for t in topicos] == ["Fundamentos", "Web", "Deploy"]
    assert len(subs) == 5
    assert len({t["x"] for t in topicos}) == 1 and topicos[0]["y"] < topicos[1]["y"] < topicos[2]["y"]
    assert {s["x"] < topicos[0]["x"] for s in subs} == {True, False}  # subtópicos dos dois lados
    arestas = mapa["graph"]["edges"]
    assert sum(1 for e in arestas if not e["dashed"]) == 2  # espinha: tópico -> próximo tópico
    assert sum(1 for e in arestas if e["dashed"]) == 5  # tópico -> subtópicos


def test_texto_sem_topicos_e_recusado(client):
    assert _importar(client, "# Só o título").status_code == 422
    assert _importar(client, "   ").status_code == 422


# ---------- progresso ----------


def _ids(mapa):
    return {n["label"]: n["id"] for n in mapa["graph"]["nodes"]}


def test_progresso_conta_so_topicos_e_subtopicos(client):
    mapa = _mapa(client)
    assert mapa["progress"] == {"total": 4, "done": 0, "learning": 0, "skipped": 0, "percent": 0}
    ids = _ids(mapa)
    for rotulo in ("Sintaxe básica", "Variáveis"):
        assert client.put(f"{MAPS}/{mapa['id']}/nodes/{ids[rotulo]}", json={"status": "done"}).status_code == 200
    client.put(f"{MAPS}/{mapa['id']}/nodes/{ids['Operadores']}", json={"status": "learning"})
    client.put(f"{MAPS}/{mapa['id']}/nodes/{ids['Estruturas de dados']}", json={"status": "skipped"})
    atual = client.get(f"{MAPS}/{mapa['id']}").json()
    assert atual["progress"] == {"total": 4, "done": 2, "learning": 1, "skipped": 1, "percent": 75}
    estados = {n["id"]: n["status"] for n in atual["nodes_state"]}
    assert estados[ids["Variáveis"]] == "done" and estados[ids["Operadores"]] == "learning"


def test_voltar_para_pendente_apaga_o_estado_e_guarda_notas(client):
    mapa = _mapa(client)
    no = _ids(mapa)["Variáveis"]
    client.put(f"{MAPS}/{mapa['id']}/nodes/{no}", json={"status": "done", "notes": "revisar tipos"})
    assert client.get(f"{MAPS}/{mapa['id']}").json()["nodes_state"][0]["notes"] == "revisar tipos"
    client.put(f"{MAPS}/{mapa['id']}/nodes/{no}", json={"status": "pending"})
    assert client.get(f"{MAPS}/{mapa['id']}").json()["progress"]["done"] == 0


def test_concluir_topico_da_xp_e_atividade_e_desfazer_tira(client):
    mapa = _mapa(client)
    no = _ids(mapa)["Variáveis"]
    xp = client.get("/api/v1/gamification").json()["xp"]
    client.put(f"{MAPS}/{mapa['id']}/nodes/{no}", json={"status": "done"})
    assert client.get("/api/v1/gamification").json()["xp"] > xp
    assert any("Variáveis" in a["title"] for a in client.get("/api/v1/dashboard").json()["recent_activity"])
    client.put(f"{MAPS}/{mapa['id']}/nodes/{no}", json={"status": "pending"})
    assert client.get("/api/v1/gamification").json()["xp"] == xp


def test_no_inexistente_ou_status_invalido(client):
    mapa = _mapa(client)
    assert client.put(f"{MAPS}/{mapa['id']}/nodes/nao-existe", json={"status": "done"}).status_code == 404
    no = _ids(mapa)["Variáveis"]
    assert client.put(f"{MAPS}/{mapa['id']}/nodes/{no}", json={"status": "voando"}).status_code == 422
    botao = _ids(mapa)["Backend"]  # só tópicos e subtópicos têm progresso
    assert client.put(f"{MAPS}/{mapa['id']}/nodes/{botao}", json={"status": "done"}).status_code == 404


# ---------- lista, renomear, apagar, outra conta ----------


def test_lista_renomeia_e_apaga(client):
    mapa = _mapa(client)
    lista = client.get(MAPS).json()
    assert [m["title"] for m in lista] == ["Python Developer"] and lista[0]["progress"]["total"] == 4
    assert "graph" not in lista[0]
    assert client.patch(f"{MAPS}/{mapa['id']}", json={"title": "Novo nome"}).json()["title"] == "Novo nome"
    assert client.delete(f"{MAPS}/{mapa['id']}").status_code == 204
    assert client.get(MAPS).json() == []


def test_mapa_de_outra_pessoa_e_invisivel(client, other_client):
    mapa = _mapa(client)
    no = _ids(mapa)["Variáveis"]
    assert other_client.get(MAPS).json() == []
    assert other_client.get(f"{MAPS}/{mapa['id']}").status_code == 404
    assert other_client.put(f"{MAPS}/{mapa['id']}/nodes/{no}", json={"status": "done"}).status_code == 404
    assert other_client.patch(f"{MAPS}/{mapa['id']}", json={"title": "x"}).status_code == 404
    assert other_client.delete(f"{MAPS}/{mapa['id']}").status_code == 404


def test_mapas_exigem_login(anonymous):
    assert anonymous.get(MAPS).status_code == 401
    assert anonymous.post(f"{MAPS}/import", json={"content": "x"}).status_code == 401


# ---------- das trilhas atuais ----------


def test_trilha_vira_mapa_visual(client):
    trilha = client.post(PATHS, json={"title": "Back-end", "technology": "Python"}).json()
    for titulo, itens in {"Fundamentos": ["Variáveis", "Funções"], "Web": ["HTTP"]}.items():
        etapa = client.post(f"{PATHS}/{trilha['id']}/stages", json={"title": titulo}).json()
        for item in itens:
            client.post(f"/api/v1/learning-stages/{etapa['id']}/items", json={"title": item})
    resposta = client.post(f"{PATHS}/{trilha['id']}/to-map")
    assert resposta.status_code == 201, resposta.text
    mapa = resposta.json()
    assert mapa["title"] == "Back-end" and mapa["source"] == "path"
    assert [n["label"] for n in mapa["graph"]["nodes"] if n["type"] == "topic"] == ["Fundamentos", "Web"]
    assert client.get(f"{PATHS}/{trilha['id']}").status_code == 200  # a trilha continua


def test_trilha_vazia_nao_vira_mapa(client):
    trilha = client.post(PATHS, json={"title": "Vazia"}).json()
    assert client.post(f"{PATHS}/{trilha['id']}/to-map").status_code == 422


# ---------- formato com fases (sem posições) ----------


def _fase_json():
    def no(id, tipo, ordem, titulo, rotulo=None, lado="center", pai=None, **extra):
        dados = {"id": id, "type": tipo, "order": ordem, "title": titulo, "side": lado, "parent": pai, "resources": []}
        if rotulo:
            dados["label"] = rotulo
        dados.update(extra)
        return dados

    nos = [
        no("fase-0", "phase", 0, "Preparação e ambiente", "Fase 0", duration="1 semana", description="Monte o ambiente.", exitCriteria="Rodar um programa.",
           resources=[{"title": "Python.org", "url": "https://python.org", "kind": "docs", "platform": "web", "cost": "Grátis", "free": True},
                      {"title": "Ruim", "url": "javascript:alert(1)"}]),
        no("fase-0-topic-1", "topic", 1, "Terminal básico", None, "left", "fase-0"),
        no("fase-0-topic-2", "topic", 2, "Git", None, "left", "fase-0"),
        no("fase-0-practice-1", "practice", 3, "Instalar o Python", None, "right", "fase-0"),
        no("fase-0-milestone", "milestone", 4, "Projeto: Olá mundo", "Entrega", "center", "fase-0"),
        no("fase-0-post", "post", 5, "Post no LinkedIn", None, "center", "fase-0"),
        no("fase-1", "phase", 6, "Lógica", "Fase 1"),
        no("fase-1-topic-1", "topic", 7, "Variáveis", None, "left", "fase-1"),
    ]
    arestas = [
        {"id": "a", "source": "fase-0", "target": "fase-1", "type": "sequence"},
        {"id": "b", "source": "fase-0", "target": "fase-0-topic-1", "type": "branch"},
    ]
    return {"schemaVersion": 1, "id": "x", "title": "Programação na Era da IA", "nodes": nos, "edges": arestas, "statuses": ["todo", "learning", "done", "skipped"]}


def test_importa_formato_com_fases_e_desenha_o_mapa(client):
    mapa = _mapa(client, _fase_json())
    assert mapa["title"] == "Programação na Era da IA" and mapa["source"] == "phases"
    nos = {n["id"]: n for n in mapa["graph"]["nodes"]}
    assert nos["fase-0"]["type"] == "topic" and nos["fase-0"]["label"] == "Fase 0 · Preparação e ambiente"
    assert nos["fase-0-topic-1"]["type"] == "subtopic" and nos["fase-0-topic-1"]["x"] < nos["fase-0"]["x"]  # teoria à esquerda
    assert nos["fase-0-practice-1"]["x"] > nos["fase-0"]["x"]  # prática à direita
    assert nos["fase-0-milestone"]["y"] > nos["fase-0"]["y"] and nos["fase-0-post"]["y"] > nos["fase-0-milestone"]["y"]
    assert nos["fase-1"]["y"] > nos["fase-0-post"]["y"]  # a fase seguinte vem depois do bloco
    assert mapa["progress"]["total"] == 8  # fases, tópicos, prática, projeto e post contam


def test_formato_com_fases_guarda_descricao_criterio_e_recursos_seguros(client):
    nos = {n["id"]: n for n in _mapa(client, _fase_json())["graph"]["nodes"]}
    info = nos["fase-0"]["info"]
    assert info["description"] == "Monte o ambiente." and info["exit"] == "Rodar um programa." and info["duration"] == "1 semana"
    assert info["resources"] == [{"title": "Python.org", "url": "https://python.org", "kind": "docs", "cost": "Grátis"}]
    assert nos["fase-0-topic-1"]["info"] is None


def test_formato_com_fases_liga_a_espinha_e_os_ramos(client):
    arestas = _mapa(client, _fase_json())["graph"]["edges"]
    pares = {(e["source"], e["target"], e["dashed"]) for e in arestas}
    assert ("fase-0", "fase-0-topic-1", True) in pares and ("fase-0", "fase-0-practice-1", True) in pares
    assert ("fase-0", "fase-0-milestone", False) in pares and ("fase-0-milestone", "fase-0-post", False) in pares
    assert ("fase-0-post", "fase-1", False) in pares


def test_formato_com_fases_sem_nenhuma_fase_e_recusado(client):
    dados = _fase_json()
    dados["nodes"] = [n for n in dados["nodes"] if n["type"] != "phase"]
    assert _importar(client, dados).status_code == 422
