from datetime import date, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.core.database import utcnow
from app.core.dates import local_today
from app.core.errors import ValidationFailed
from app.modules.learning.models import Course
from app.modules.auth.models import User
from app.modules.catalog.service import get_owned
from app.modules.learning import schemas as learning_schemas
from app.modules.learning import service as learning_service
from app.modules.learning.models import Video
from app.modules.maps import graph as map_graph
from app.modules.maps import schemas as map_schemas
from app.modules.maps import service as map_service
from app.modules.maps.models import MapNodeProgress, RoadmapMap
from app.modules.schedule import schemas
from app.modules.schedule.planner import Entry, plan
from app.modules.schedule.models import ScheduleItem


def monday_of(day: date) -> date:
    return day - timedelta(days=day.weekday())


def _percent(done: int, planned: int) -> int:
    return round(done * 100 / planned) if planned else 0


def _attach_map_state(db: Session, user: User, items) -> None:
    """Marca os itens de mapa como feitos quando o tópico do mapa está concluído."""
    map_ids = {item.map_id for item in items if item.map_id}
    if not map_ids:
        return
    done = {
        (row.map_id, row.node_id)
        for row in db.scalars(select(MapNodeProgress).where(MapNodeProgress.user_id == user.id, MapNodeProgress.map_id.in_(map_ids)))
        if row.status == "done"
    }
    for item in items:
        if item.map_id:
            item.map_done = (item.map_id, item.map_node_id) in done


def week(db: Session, user: User, start: date) -> dict:
    first = monday_of(start)
    last = first + timedelta(days=6)
    items = db.scalars(
        select(ScheduleItem)
        .where(ScheduleItem.user_id == user.id, ScheduleItem.plan_date >= first, ScheduleItem.plan_date <= last)
        .options(selectinload(ScheduleItem.video))
        .order_by(ScheduleItem.plan_date, ScheduleItem.id)
    ).all()
    _attach_map_state(db, user, items)
    days = []
    for offset in range(7):
        day = first + timedelta(days=offset)
        today_items = [item for item in items if item.plan_date == day]
        planned = sum(item.planned_minutes for item in today_items)
        done = sum(item.planned_minutes for item in today_items if item.done)
        days.append(
            {"date": day, "items": today_items, "planned_minutes": planned, "done_minutes": done, "percent": _percent(done, planned)}
        )
    planned = sum(day["planned_minutes"] for day in days)
    done = sum(day["done_minutes"] for day in days)
    return {
        "week_start": first,
        "week_end": last,
        "days": days,
        "planned_minutes": planned,
        "done_minutes": done,
        "percent": _percent(done, planned),
    }


def add(db: Session, user: User, data: schemas.ScheduleCreate) -> ScheduleItem:
    if data.video_id is not None:
        video = get_owned(db, Video, data.video_id, user.id)
        minutes = data.planned_minutes or max(1, video.duration_minutes)
        item = ScheduleItem(user_id=user.id, plan_date=data.date, video_id=video.id, planned_minutes=minutes)
    else:
        item = ScheduleItem(user_id=user.id, plan_date=data.date, title=data.title, planned_minutes=data.planned_minutes)
    db.add(item)
    db.commit()
    db.refresh(item)
    _attach_map_state(db, user, [item])
    return item


def update(db: Session, user: User, item_id: int, data: schemas.ScheduleUpdate) -> ScheduleItem:
    item = get_owned(db, ScheduleItem, item_id, user.id)
    changes = data.changes()
    done = changes.pop("done", None)
    if "date" in changes:
        item.plan_date = changes["date"]
    if "planned_minutes" in changes:
        item.planned_minutes = changes["planned_minutes"]
    if done is not None:
        if item.video is not None:
            # Concluir um item de vídeo é assistir o vídeo: reaproveita XP e atividade da Biblioteca.
            learning_service.update_video(db, user, item.video_id, learning_schemas.VideoUpdate(completed=done))
        elif item.map_id:
            map_service.update_node(db, user, item.map_id, item.map_node_id, map_schemas.NodeUpdate(status="done" if done else "pending"))
        else:
            item.done_at = utcnow() if done and item.done_at is None else (item.done_at if done else None)
    db.commit()
    db.refresh(item)
    _attach_map_state(db, user, [item])
    return item


def remove(db: Session, user: User, item_id: int) -> None:
    db.delete(get_owned(db, ScheduleItem, item_id, user.id))
    db.commit()


def generate(db: Session, user: User, data: schemas.ScheduleGenerate) -> dict:
    """Monta o cronograma: vídeos pendentes dos cursos e tópicos pendentes dos mapas, nos dias com tempo livre."""
    start = data.start or local_today(user.timezone)
    if data.replace:
        old = db.scalars(
            select(ScheduleItem).where(ScheduleItem.user_id == user.id, ScheduleItem.auto.is_(True), ScheduleItem.plan_date >= start).options(selectinload(ScheduleItem.video))
        ).all()
        _attach_map_state(db, user, old)
        for item in old:
            if not item.done:
                db.delete(item)
        db.flush()
    scheduled = db.scalars(select(ScheduleItem).where(ScheduleItem.user_id == user.id)).all()
    scheduled_videos = {item.video_id for item in scheduled if item.video_id}
    scheduled_nodes = {(item.map_id, item.map_node_id) for item in scheduled if item.map_id}

    courses = (
        db.scalars(select(Course).where(Course.user_id == user.id).order_by(Course.id)).all()
        if data.course_ids is None
        else [get_owned(db, Course, course_id, user.id) for course_id in data.course_ids]
    )
    maps = (
        db.scalars(select(RoadmapMap).where(RoadmapMap.user_id == user.id).order_by(RoadmapMap.id)).all()
        if data.map_ids is None
        else [get_owned(db, RoadmapMap, map_id, user.id) for map_id in data.map_ids]
    )

    sources: list[list[Entry]] = []
    candidates = 0
    to_place = 0
    for course in courses:
        pending = [video for video in course.videos if video.completed_at is None]
        candidates += len(pending)
        queue = [Entry(("video", video.id), video.duration_minutes or data.topic_minutes, video) for video in pending if video.id not in scheduled_videos]
        to_place += sum(entry.minutes for entry in queue)
        if queue:
            sources.append(queue)
    for record in maps:
        progress = {
            row.node_id: row.status
            for row in db.scalars(select(MapNodeProgress).where(MapNodeProgress.user_id == user.id, MapNodeProgress.map_id == record.id))
        }
        nodes = sorted((n for n in record.graph["nodes"] if n["type"] in map_graph.PROGRESS_TYPES), key=lambda n: (n["y"], n["x"]))
        pending = [n for n in nodes if progress.get(n["id"]) not in ("done", "skipped")]
        candidates += len(pending)
        queue = [Entry(("map", record.id, n["id"]), data.topic_minutes, n) for n in pending if (record.id, n["id"]) not in scheduled_nodes]
        to_place += sum(entry.minutes for entry in queue)
        if queue:
            sources.append(queue)
    if candidates == 0:
        raise ValidationFailed("Não há nada para estudar: cadastre cursos com vídeos ou importe um mapa de roadmap.")

    days = [(start + timedelta(days=offset), data.minutes_per_day[(start + timedelta(days=offset)).weekday()]) for offset in range(data.weeks * 7)]
    created, planned = 0, 0
    placed_days: list[date] = []
    for day, entry in plan(sources, days):
        if entry.key[0] == "video":
            db.add(ScheduleItem(user_id=user.id, plan_date=day, video_id=entry.payload.id, planned_minutes=max(1, entry.minutes), auto=True))
        else:
            db.add(ScheduleItem(user_id=user.id, plan_date=day, map_id=entry.key[1], map_node_id=entry.key[2], title=entry.payload["label"][:200] or "Tópico", planned_minutes=max(1, entry.minutes), auto=True))
        created += 1
        planned += max(1, entry.minutes)
        placed_days.append(day)
    db.commit()
    return {
        "created": created,
        "week_start": monday_of(placed_days[0] if placed_days else start),
        "planned_minutes": planned,
        "left_over_minutes": max(0, to_place - planned),
        "first_date": min(placed_days) if placed_days else None,
        "last_date": max(placed_days) if placed_days else None,
    }
