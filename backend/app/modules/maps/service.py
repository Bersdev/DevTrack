from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.errors import NotFoundError, ValidationFailed
from app.modules.activity.service import record_activity
from app.modules.auth.models import User
from app.modules.catalog.service import get_owned
from app.modules.gamification import rules
from app.modules.gamification.service import evaluate_achievements, revoke_xp, sync_xp
from app.modules.learning.csv_import import parse_roadmap_csv
from app.modules.learning.models import LearningPath
from app.modules.maps import graph as graphs
from app.modules.maps import schemas
from app.modules.maps.models import MapNodeProgress, RoadmapMap

import json
import re


def _parse(content: str) -> graphs.ParsedMap:
    if len(content) > graphs.MAX_CONTENT_CHARS:
        raise ValidationFailed("O arquivo é grande demais (limite de 2 MB).")
    text = content.strip()
    if not text:
        raise ValidationFailed("O arquivo está vazio.")
    if text.startswith(("{", "[")):
        return graphs.parse_roadmapsh(text)
    if re.search(r"^\s*(#|-|\*|\d+[.)])\s", text, re.MULTILINE):
        return graphs.parse_outline(text)
    stages = parse_roadmap_csv(text)
    return graphs.ParsedMap(None, "csv", graphs.layout("Roadmap", [(stage.title, [item.title for item in stage.items][:60]) for stage in stages]))


def _create(db: Session, user: User, title: str, source: str, graph: dict) -> RoadmapMap:
    record = RoadmapMap(user_id=user.id, title=title[:200], source=source, graph_json=json.dumps(graph, ensure_ascii=False))
    db.add(record)
    db.flush()
    record_activity(db, user.id, "map_created", f"Mapa criado: {record.title}", "map", record.id)
    db.commit()
    return record


def import_map(db: Session, user: User, data: schemas.MapImport) -> RoadmapMap:
    parsed = _parse(data.content)
    return _create(db, user, data.title or parsed.title or "Roadmap", parsed.source, parsed.graph)


def from_path(db: Session, user: User, path_id: int) -> RoadmapMap:
    path = get_owned(db, LearningPath, path_id, user.id)
    sections = [(stage.title, [item.title for item in stage.items][:60]) for stage in path.stages if stage.title]
    if not sections:
        raise ValidationFailed("Esta trilha não tem etapas para virar mapa.")
    return _create(db, user, path.title, "path", graphs.layout(path.title, sections))


def _progress(record: RoadmapMap, rows: list[MapNodeProgress]) -> dict:
    ids = {node["id"] for node in record.graph["nodes"] if node["type"] in graphs.PROGRESS_TYPES}
    status = [row.status for row in rows if row.node_id in ids]
    total, done = len(ids), status.count("done")
    skipped = status.count("skipped")
    return {
        "total": total,
        "done": done,
        "learning": status.count("learning"),
        "skipped": skipped,
        "percent": round((done + skipped) * 100 / total) if total else 0,
    }


def _rows(db: Session, user: User, map_id: int) -> list[MapNodeProgress]:
    return list(db.scalars(select(MapNodeProgress).where(MapNodeProgress.user_id == user.id, MapNodeProgress.map_id == map_id)))


def summary(db: Session, user: User, record: RoadmapMap) -> dict:
    return {"id": record.id, "title": record.title, "source": record.source, "created_at": record.created_at, "progress": _progress(record, _rows(db, user, record.id))}


def list_maps(db: Session, user: User) -> list[dict]:
    records = db.scalars(select(RoadmapMap).where(RoadmapMap.user_id == user.id).order_by(RoadmapMap.id.desc()))
    return [summary(db, user, record) for record in records]


def detail(db: Session, user: User, map_id: int) -> dict:
    record = get_owned(db, RoadmapMap, map_id, user.id)
    rows = _rows(db, user, map_id)
    return {
        **summary(db, user, record),
        "graph": record.graph,
        "nodes_state": [{"id": row.node_id, "status": row.status, "notes": row.notes} for row in rows],
    }


def rename(db: Session, user: User, map_id: int, title: str) -> dict:
    record = get_owned(db, RoadmapMap, map_id, user.id)
    record.title = title
    db.commit()
    return summary(db, user, record)


def delete(db: Session, user: User, map_id: int) -> None:
    record = get_owned(db, RoadmapMap, map_id, user.id)
    for row in _rows(db, user, map_id):
        revoke_xp(db, user.id, rules.MAP_NODE_COMPLETED, row.id)
    db.delete(record)
    db.commit()


def update_node(db: Session, user: User, map_id: int, node_id: str, data: schemas.NodeUpdate) -> dict:
    record = get_owned(db, RoadmapMap, map_id, user.id)
    node = next((item for item in record.graph["nodes"] if item["id"] == node_id and item["type"] in graphs.PROGRESS_TYPES), None)
    if node is None:
        raise NotFoundError("Tópico não encontrado neste mapa.")
    row = db.scalar(select(MapNodeProgress).where(MapNodeProgress.map_id == map_id, MapNodeProgress.node_id == node_id))
    if row is None:
        row = MapNodeProgress(user_id=user.id, map_id=map_id, node_id=node_id)
        db.add(row)
        db.flush()
    was_done = row.status == "done"
    if data.status is not None:
        row.status = data.status
    if data.notes is not None:
        row.notes = data.notes or None
    if row.status == "done" and not was_done:
        sync_xp(db, user.id, rules.MAP_NODE_COMPLETED, row.id, rules.XP_RULES[rules.MAP_NODE_COMPLETED])
        record_activity(db, user.id, "map_node_completed", f"Tópico concluído: {node['label']}", "map", record.id)
    elif was_done and row.status != "done":
        revoke_xp(db, user.id, rules.MAP_NODE_COMPLETED, row.id)
    if row.status == "pending" and not row.notes:
        db.delete(row)
    evaluate_achievements(db, user.id)
    db.commit()
    return {"id": node_id, "status": row.status if row.status else "pending", "notes": row.notes}
