"""Resumo do Início (R1) e calendário: lê os outros módulos, nunca grava nada."""

from datetime import date

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.dates import local_today
from app.core.enums import TaskStatus
from app.core.errors import ValidationFailed
from app.modules.auth.models import User
from app.modules.career.models import Post, PostStatus
from app.modules.goals import service as goals_service
from app.modules.learning.models import Course, CourseWeek
from app.modules.notes import service as notes_service
from app.modules.planning import service as planning_service
from app.modules.planning.models import Phase, PhaseStatus, PipelineItem, PipelineStatus
from app.modules.schedule import service as schedule_service
from app.modules.study_sessions.models import StudySession
from app.modules.tasks.models import Task

MAX_CALENDAR_DAYS = 366


def _count(db: Session, *conditions) -> int:
    return db.scalar(select(func.count()).where(*conditions)) or 0


def _overdue(db: Session, user: User, today: date) -> dict:
    tasks = db.scalars(
        select(Task)
        .where(Task.user_id == user.id, Task.due_date < today, Task.status != TaskStatus.DONE)
        .order_by(Task.due_date, Task.id)
    )
    phases = db.scalars(
        select(Phase)
        .where(Phase.user_id == user.id, Phase.end_date < today, Phase.status != PhaseStatus.DONE)
        .order_by(Phase.end_date, Phase.id)
    )
    items = db.scalars(
        select(PipelineItem)
        .where(
            PipelineItem.user_id == user.id,
            PipelineItem.end_date < today,
            PipelineItem.status != PipelineStatus.DONE,
            PipelineItem.archived_at.is_(None),
        )
        .order_by(PipelineItem.end_date, PipelineItem.id)
    )
    posts = db.scalars(
        select(Post)
        .where(
            Post.user_id == user.id,
            Post.planned_date < today,
            Post.status != PostStatus.PUBLISHED,
            Post.archived_at.is_(None),
        )
        .order_by(Post.planned_date, Post.id)
    )
    weeks = db.execute(
        select(CourseWeek, Course.title)
        .join(Course, Course.id == CourseWeek.course_id)
        .where(CourseWeek.user_id == user.id, CourseWeek.study_date < today, CourseWeek.status != "done")
        .order_by(CourseWeek.study_date, CourseWeek.id)
    )
    return {
        "tasks": [{"id": t.id, "title": t.title, "due_date": t.due_date} for t in tasks],
        "phases": [{"id": p.id, "number": p.number, "name": p.name, "end_date": p.end_date} for p in phases],
        "pipeline": [{"id": i.id, "pipeline": i.pipeline, "title": i.title, "end_date": i.end_date} for i in items],
        "posts": [{"id": p.id, "title": p.title, "planned_date": p.planned_date} for p in posts],
        "course_weeks": [
            {"id": w.id, "label": w.label, "course_id": w.course_id, "course_title": title, "study_date": w.study_date}
            for w, title in weeks
        ],
    }


def overview(db: Session, user: User) -> dict:
    today = local_today(user.timezone)
    monday = schedule_service.monday_of(today)

    week = schedule_service.week(db, user, today)
    day = next(d for d in week["days"] if d["date"] == today)
    logged = db.scalar(
        select(func.coalesce(func.sum(StudySession.duration_minutes), 0)).where(
            StudySession.user_id == user.id, StudySession.study_date == today
        )
    )
    checklist = notes_service.list_items(db, user, f"week:{monday.isoformat()}")

    return {
        "today": today,
        "goals": goals_service.list_goals(db, user, active=True),
        "today_plan": {
            "items": day["items"],
            "planned_minutes": day["planned_minutes"],
            "done_minutes": day["done_minutes"],
            "logged_minutes": logged,
        },
        "week": {
            "hours": planning_service.hours_week(db, user, monday),
            "checklist": {"items": checklist, "done": sum(1 for i in checklist if i.done), "total": len(checklist)},
        },
        "overdue": _overdue(db, user, today),
        "progress": {
            "phases_done": _count(db, Phase.user_id == user.id, Phase.status == PhaseStatus.DONE),
            "phases_total": _count(db, Phase.user_id == user.id),
            "course_weeks_done": _count(db, CourseWeek.user_id == user.id, CourseWeek.status == "done"),
            "course_weeks_total": _count(db, CourseWeek.user_id == user.id),
        },
    }


def _overlaps(start_col, end_col, start: date, end: date):
    """Período [início, fim] que encosta no intervalo pedido; um dos lados pode faltar."""
    first = func.coalesce(start_col, end_col)
    last = func.coalesce(end_col, start_col)
    return first <= end, last >= start


def calendar(db: Session, user: User, start: date, end: date) -> list[dict]:
    if end < start:
        raise ValidationFailed("O fim do período vem antes do início.")
    if (end - start).days + 1 > MAX_CALENDAR_DAYS:
        raise ValidationFailed("O período do calendário vai até um ano.")

    def event(kind, ref_id, title, first, last, done):
        return {"kind": kind, "id": ref_id, "title": title, "start": first or last, "end": last or first, "done": done}

    events = []
    for p in db.scalars(
        select(Phase).where(Phase.user_id == user.id, *_overlaps(Phase.start_date, Phase.end_date, start, end))
    ):
        events.append(event("phase", p.id, p.name, p.start_date, p.end_date, p.status == PhaseStatus.DONE))
    for i in db.scalars(
        select(PipelineItem).where(
            PipelineItem.user_id == user.id,
            PipelineItem.archived_at.is_(None),
            *_overlaps(PipelineItem.start_date, PipelineItem.end_date, start, end),
        )
    ):
        events.append(event("pipeline", i.id, i.title, i.start_date, i.end_date, i.status == PipelineStatus.DONE))
    for p in db.scalars(
        select(Post).where(
            Post.user_id == user.id, Post.archived_at.is_(None), Post.planned_date >= start, Post.planned_date <= end
        )
    ):
        events.append(event("post", p.id, p.title, p.planned_date, p.planned_date, p.status == PostStatus.PUBLISHED))
    for t in db.scalars(select(Task).where(Task.user_id == user.id, Task.due_date >= start, Task.due_date <= end)):
        events.append(event("task", t.id, t.title, t.due_date, t.due_date, t.status == TaskStatus.DONE))
    for w, title in db.execute(
        select(CourseWeek, Course.title)
        .join(Course, Course.id == CourseWeek.course_id)
        .where(CourseWeek.user_id == user.id, CourseWeek.study_date >= start, CourseWeek.study_date <= end)
    ):
        events.append(event("course_week", w.id, f"{title} · {w.label}", w.study_date, w.study_date, w.status == "done"))

    events.sort(key=lambda e: (e["start"], e["kind"], e["id"]))
    return events
