"""Grafo do mapa: ler o JSON do roadmap.sh, gerar um mapa de um texto em tópicos e desenhar o layout.

Tudo que entra é validado e reduzido a um formato próprio (nós e ligações com campos conhecidos).
Nada do arquivo original é guardado ou renderizado como veio: cores só em hexadecimal, links só
http(s), textos curtos e tipos de nó de uma lista fixa.
"""

import json
import re
from dataclasses import dataclass

from app.core.errors import ValidationFailed

MAX_NODES = 1500
MAX_EDGES = 3000
MAX_CONTENT_CHARS = 2_000_000
MAX_COORDINATE = 1_000_000
PROGRESS_TYPES = {"topic", "subtopic"}
NODE_TYPES = {"title", "topic", "subtopic", "section", "paragraph", "label", "button", "linksgroup", "vertical", "horizontal"}
DEFAULT_SIZE = {
    "title": (260, 44),
    "topic": (240, 50),
    "subtopic": (240, 44),
    "section": (150, 100),
    "paragraph": (220, 60),
    "label": (120, 30),
    "button": (160, 44),
    "linksgroup": (240, 160),
    "vertical": (2, 120),
    "horizontal": (120, 2),
}
_HEX = re.compile(r"^#[0-9a-fA-F]{3,8}$")


def _text(value, limit=200) -> str:
    return value.strip()[:limit] if isinstance(value, str) else ""


def _color(value) -> str | None:
    return value if isinstance(value, str) and _HEX.match(value) else None


def _url(value) -> str | None:
    if not isinstance(value, str):
        return None
    value = value.strip()
    return value[:500] if re.match(r"^https?://[^\s]+$", value, re.IGNORECASE) else None


def _number(value, default=None, low=-MAX_COORDINATE, high=MAX_COORDINATE):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return default
    if not low <= value <= high:
        raise ValidationFailed("O mapa tem coordenadas fora do limite.")
    return value


def _node(raw: dict) -> dict | None:
    kind = raw.get("type")
    node_id = _text(raw.get("id"), 64)
    if kind not in NODE_TYPES or not node_id:
        return None
    # `position` é o que o roadmap.sh desenha; `positionAbsolute` fica desatualizado nos arquivos dele.
    position = raw.get("position") or raw.get("positionAbsolute") or {}
    x, y = _number(position.get("x")), _number(position.get("y"))
    if x is None or y is None:
        return None
    data = raw.get("data") if isinstance(raw.get("data"), dict) else {}
    style = data.get("style") if isinstance(data.get("style"), dict) else {}
    raw_style = raw.get("style") if isinstance(raw.get("style"), dict) else {}
    measured = raw.get("measured") if isinstance(raw.get("measured"), dict) else {}
    default_w, default_h = DEFAULT_SIZE[kind]
    width = _number(raw.get("width") or measured.get("width") or raw_style.get("width"), default_w, 1, 5000)
    height = _number(raw.get("height") or measured.get("height") or raw_style.get("height"), default_h, 1, 5000)
    links = []
    for link in data.get("links") or []:
        if isinstance(link, dict) and _url(link.get("url")) and len(links) < 30:
            links.append({"label": _text(link.get("label"), 120), "url": _url(link.get("url"))})
    return {
        "id": node_id,
        "type": kind,
        "x": x,
        "y": y,
        "width": width,
        "height": height,
        "label": _text(data.get("label")),
        "fontSize": min(max(_number(style.get("fontSize"), 17, 8, 60), 8), 60),
        "bg": _color(style.get("backgroundColor") or data.get("backgroundColor")),
        "border": _color(style.get("borderColor") or data.get("borderColor")),
        "color": _color(data.get("color")),
        "href": _url(data.get("href")),
        "links": links,
        "dashed": kind == "vertical" and str(style.get("strokeDasharray", "0")) not in ("0", "", "None"),
        "stroke": _color(style.get("stroke")),
        "info": None,
    }


def _edge(raw: dict, ids: set[str]) -> dict | None:
    source, target = raw.get("source"), raw.get("target")
    if source not in ids or target not in ids or source == target:
        return None
    style = raw.get("style") if isinstance(raw.get("style"), dict) else {}
    data = raw.get("data") if isinstance(raw.get("data"), dict) else {}
    dash = str(style.get("strokeDasharray", "0"))
    return {
        "id": _text(raw.get("id"), 120) or f"{source}-{target}",
        "source": source,
        "target": target,
        "dashed": data.get("edgeStyle") == "dashed" or dash not in ("0", "", "None"),
        "color": _color(style.get("stroke")) or "#2b78e4",
        "width": min(max(_number(style.get("strokeWidth"), 3.5, 0.5, 12), 0.5), 12),
        "sourceHandle": _text(raw.get("sourceHandle"), 8) or None,
        "targetHandle": _text(raw.get("targetHandle"), 8) or None,
    }


@dataclass
class ParsedMap:
    title: str | None
    source: str
    graph: dict


def _is_phases(raw: dict) -> bool:
    """Formato de trilha por fases: nós com "type": "phase" e "parent", sem posições."""
    nodes = [node for node in raw.get("nodes", []) if isinstance(node, dict)]
    return any(node.get("type") == "phase" for node in nodes) and not any(node.get("position") or node.get("positionAbsolute") for node in nodes)


def parse_roadmapsh(content: str) -> ParsedMap:
    """Lê o JSON do roadmap.sh (nós e ligações do editor deles) e o reduz ao nosso formato."""
    try:
        raw = json.loads(content)
    except json.JSONDecodeError as error:
        raise ValidationFailed("O arquivo não é um JSON válido.") from error
    if not isinstance(raw, dict) or not isinstance(raw.get("nodes"), list):
        raise ValidationFailed("O JSON precisa ter a lista \"nodes\" (formato do roadmap.sh).")
    if len(raw["nodes"]) > MAX_NODES or len(raw.get("edges") or []) > MAX_EDGES:
        raise ValidationFailed(f"O mapa pode ter até {MAX_NODES} nós e {MAX_EDGES} ligações.")
    if _is_phases(raw):
        return parse_phases(raw)
    nodes, seen = [], set()
    for item in raw["nodes"]:
        node = _node(item) if isinstance(item, dict) else None
        if node and node["id"] not in seen:
            seen.add(node["id"])
            nodes.append(node)
    if not any(node["type"] in PROGRESS_TYPES for node in nodes):
        raise ValidationFailed("O mapa não tem nenhum tópico para estudar.")
    edges = [edge for item in raw.get("edges") or [] if isinstance(item, dict) and (edge := _edge(item, seen))]
    title = raw.get("title")
    if isinstance(title, dict):
        title = title.get("page") or title.get("card")
    return ParsedMap(_text(title) or None, "roadmapsh", {"nodes": nodes, "edges": edges})


# ---------- layout gerado (texto em tópicos, CSV e trilhas) ----------

TOPIC_W, TOPIC_H = 260, 50
SUB_W, SUB_H, SUB_GAP = 240, 44, 12
SIDE_GAP = 70


def layout(title: str, sections: list[tuple[str, list[str]]]) -> dict:
    """Espinha vertical de tópicos amarelos, com os subtópicos dos dois lados, como no roadmap.sh."""
    nodes = [
        {"id": "title", "type": "title", "x": -TOPIC_W / 2, "y": -110, "width": TOPIC_W, "height": 44, "label": title[:200], "fontSize": 28}
    ]
    edges = []
    y = 0.0
    previous = None
    for index, (topic_title, subtopics) in enumerate(sections):
        left = subtopics[0::2]
        right = subtopics[1::2]
        rows = max(len(left), len(right))
        block = max(TOPIC_H + 70, rows * (SUB_H + SUB_GAP) + 40)
        topic_id = f"t{index}"
        nodes.append({"id": topic_id, "type": "topic", "x": -TOPIC_W / 2, "y": y + (block - TOPIC_H) / 2, "width": TOPIC_W, "height": TOPIC_H, "label": topic_title[:200], "fontSize": 17})
        for side, items, x in (("l", left, -TOPIC_W / 2 - SIDE_GAP - SUB_W), ("r", right, TOPIC_W / 2 + SIDE_GAP)):
            top = y + (block - len(items) * (SUB_H + SUB_GAP) + SUB_GAP) / 2
            for position, sub_title in enumerate(items):
                sub_id = f"s{index}{side}{position}"
                nodes.append({"id": sub_id, "type": "subtopic", "x": x, "y": top + position * (SUB_H + SUB_GAP), "width": SUB_W, "height": SUB_H, "label": sub_title[:200], "fontSize": 17})
                edges.append({"id": f"e-{topic_id}-{sub_id}", "source": topic_id, "target": sub_id, "dashed": True, "color": "#2b78e4", "width": 3.5})
        if previous:
            edges.append({"id": f"e-{previous}-{topic_id}", "source": previous, "target": topic_id, "dashed": False, "color": "#2b78e4", "width": 3.5})
        previous = topic_id
        y += block
    return {"nodes": nodes, "edges": edges}


# ---------- trilha por fases (sem posições): o layout é gerado ----------

PHASE_W = 280
CENTER_GAP = 34
COLORS = {"milestone": "#c6efce", "post": "#cfe2ff"}


def _height(label: str, width: float, font: int = 17, minimum: int = 44) -> int:
    per_line = max(4, int((width - 16) / (font * 0.55)))
    lines = max(1, -(-len(label) // per_line))
    return max(minimum, lines * int(font * 1.25) + 18)


def _info(raw: dict) -> dict | None:
    resources = []
    for item in raw.get("resources") or []:
        if isinstance(item, dict) and _url(item.get("url")) and len(resources) < 20:
            resources.append({
                "title": _text(item.get("title"), 120) or _url(item.get("url")),
                "url": _url(item.get("url")),
                "kind": _text(item.get("kind"), 30),
                "cost": _text(item.get("cost"), 40),
            })
    info = {
        "description": _text(raw.get("description"), 2000),
        "exit": _text(raw.get("exitCriteria"), 1000),
        "duration": _text(raw.get("duration"), 60),
        "resources": resources,
    }
    return info if any(info.values()) else None


def _structured_node(raw: dict, node_id: str, kind: str, label: str, x: float, y: float, width: float, height: float, bg: str | None) -> dict:
    return {
        "id": node_id, "type": kind, "x": x, "y": y, "width": width, "height": height, "label": label[:200], "fontSize": 17,
        "bg": bg, "border": None, "color": None, "href": None, "links": [], "dashed": False, "stroke": None, "info": _info(raw),
    }


def parse_phases(raw: dict) -> ParsedMap:
    """Trilha por fases: cada fase vira um tópico na espinha, com a teoria à esquerda, a prática à direita
    e o projeto e o post embaixo. Descrição, critério de conclusão e recursos vão para o painel do tópico."""
    items = [node for node in raw["nodes"] if isinstance(node, dict) and _text(node.get("id"), 64)]
    order = lambda node: (_number(node.get("order"), 0, -1e6, 1e6), _text(node.get("id"), 64))  # noqa: E731
    phases = sorted((node for node in items if node.get("type") == "phase"), key=order)
    if not phases:
        raise ValidationFailed("A trilha não tem nenhuma fase.")
    ids = {_text(node["id"], 64) for node in items}
    nodes = [{
        "id": "title", "type": "title", "x": -PHASE_W / 2, "y": -110, "width": PHASE_W, "height": 44,
        "label": _text(raw.get("title"), 200) or "Roadmap", "fontSize": 28, "bg": None, "border": None, "color": None,
        "href": None, "links": [], "dashed": False, "stroke": None, "info": None,
    }]
    edges, y, previous_tail = [], 0.0, None

    def edge(source, target, dashed):
        edges.append({"id": f"e-{source}-{target}"[:120], "source": source, "target": target, "dashed": dashed, "color": "#2b78e4", "width": 3.5})

    for phase in phases:
        phase_id = _text(phase["id"], 64)
        children = sorted((n for n in items if _text(n.get("parent"), 64) == phase_id and n is not phase), key=order)
        left = [n for n in children if n.get("side") == "left"]
        right = [n for n in children if n.get("side") == "right"]
        center = [n for n in children if n.get("side") not in ("left", "right")]
        label = f"{_text(phase.get('label'), 40)} · {_text(phase.get('title'))}" if phase.get("label") else _text(phase.get("title"))
        phase_h = _height(label, PHASE_W, minimum=56)

        def title_of(node):
            return _text(node.get("title")) or _text(node.get("label")) or _text(node.get("id"), 64)

        def stack(group):
            return [(n, _height(title_of(n), SUB_W)) for n in group]

        left_stack, right_stack = stack(left), stack(right)
        side_h = lambda s: sum(h for _, h in s) + max(0, len(s) - 1) * SUB_GAP  # noqa: E731
        block = max(phase_h + 80, side_h(left_stack), side_h(right_stack)) + 40
        phase_y = y + (block - phase_h) / 2
        nodes.append(_structured_node(phase, phase_id, "topic", label, -PHASE_W / 2, phase_y, PHASE_W, phase_h, None))
        if previous_tail:
            edge(previous_tail, phase_id, False)
        for group, x in ((left_stack, -PHASE_W / 2 - SIDE_GAP - SUB_W), (right_stack, PHASE_W / 2 + SIDE_GAP)):
            top = y + (block - side_h(group)) / 2
            for node, height in group:
                child_id = _text(node["id"], 64)
                nodes.append(_structured_node(node, child_id, "subtopic", title_of(node), x, top, SUB_W, height, None))
                edge(phase_id, child_id, True)
                top += height + SUB_GAP
        tail, cursor = phase_id, y + block
        for node in center:
            height = _height(title_of(node), PHASE_W)
            child_id = _text(node["id"], 64)
            nodes.append(_structured_node(node, child_id, "topic", title_of(node), -PHASE_W / 2, cursor, PHASE_W, height, COLORS.get(node.get("type"))))
            edge(tail, child_id, False)
            tail, cursor = child_id, cursor + height + CENTER_GAP
        previous_tail = tail
        y = cursor + (60 - CENTER_GAP if center else 0)
    del ids
    return ParsedMap(_text(raw.get("title")) or None, "phases", {"nodes": nodes, "edges": edges})


def parse_outline(content: str) -> ParsedMap:
    """Texto em tópicos: "# Título", "## Tópico" e "- subtópico" (ou "* subtópico", "### subtópico")."""
    title, sections = None, []
    for line in content.splitlines():
        text = line.strip()
        if text.startswith("# ") and title is None and not sections:
            title = text[2:].strip()
        elif text.startswith("## "):
            sections.append((text[3:].strip(), []))
        elif sections and (text.startswith(("- ", "* ", "### ")) or re.match(r"^\d+[.)] ", text)):
            sections[-1][1].append(re.sub(r"^(- |\* |### |\d+[.)] )", "", text).strip())
    sections = [(name, [sub for sub in subs if sub][:60]) for name, subs in sections if name][:100]
    if not sections:
        raise ValidationFailed("Não achei tópicos. Use \"## Tópico\" e, abaixo, \"- subtópico\".")
    return ParsedMap(title or None, "outline", layout(title or "Roadmap", sections))
