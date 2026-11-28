from datetime import date, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.core.database import utcnow
from app.modules.auth.models import User
from app.modules.catalog.service import get_owned
from app.modules.learning import schemas as learning_schemas
from app.modules.learning import service as learning_service
from app.modules.learning.models import Video
from app.modules.schedule import schemas
from app.modules.schedule.models import ScheduleItem


def monday_of(day: date) -> date:
    return day - timedelta(days=day.weekday())


def _percent(done: int, planned: int) -> int:
    return round(done * 100 / planned) if planned else 0


def week(db: Session, user: User, start: date) -> dict:
    first = monday_of(start)
    last = first + timedelta(days=6)
    items = db.scalars(
        select(ScheduleItem)
        .where(ScheduleItem.user_id == user.id, ScheduleItem.plan_date >= first, ScheduleItem.plan_date <= last)
        .options(selectinload(ScheduleItem.video))
        .order_by(ScheduleItem.plan_date, ScheduleItem.id)
    ).all()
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
        else:
            item.done_at = utcnow() if done and item.done_at is None else (item.done_at if done else None)
    db.commit()
    db.refresh(item)
    return item


def remove(db: Session, user: User, item_id: int) -> None:
    db.delete(get_owned(db, ScheduleItem, item_id, user.id))
    db.commit()
