from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import utcnow
from app.modules.auth.models import User
from app.modules.career import schemas
from app.modules.career.models import Job, Post
from app.modules.catalog.service import get_owned
from app.modules.planning.models import Phase


def check_links(db: Session, user: User, project_id: int | None = None, phase_id: int | None = None) -> None:
    """Projeto e fase ligados precisam ser da própria pessoa (senão, 404 como se não existissem)."""
    from app.modules.projects.models import Project  # importação local: evita ciclo entre módulos

    if project_id is not None:
        get_owned(db, Project, project_id, user.id)
    if phase_id is not None:
        get_owned(db, Phase, phase_id, user.id)


def _list(db: Session, model, user: User, archived: bool, *order):
    query = select(model).where(model.user_id == user.id)
    query = query.where(model.archived_at.is_not(None) if archived else model.archived_at.is_(None))
    return list(db.scalars(query.order_by(*order)))


def _update(record, changes: dict) -> None:
    archived = changes.pop("archived", None)
    if archived is not None:
        record.archived_at = (record.archived_at or utcnow()) if archived else None
    for field, value in changes.items():
        setattr(record, field, value)


# ---------- posts ----------


def list_posts(db: Session, user: User, archived: bool = False) -> list[Post]:
    return _list(db, Post, user, archived, Post.planned_date.is_(None), Post.planned_date, Post.id)


def create_post(db: Session, user: User, data: schemas.PostCreate) -> Post:
    check_links(db, user, data.project_id, data.phase_id)
    post = Post(user_id=user.id, **data.model_dump())
    db.add(post)
    db.commit()
    return post


def update_post(db: Session, user: User, post_id: int, data: schemas.PostUpdate) -> Post:
    post = get_owned(db, Post, post_id, user.id)
    changes = data.changes()
    check_links(db, user, changes.get("project_id"), changes.get("phase_id"))
    _update(post, changes)
    db.commit()
    return post


def delete_post(db: Session, user: User, post_id: int) -> None:
    db.delete(get_owned(db, Post, post_id, user.id))
    db.commit()


# ---------- vagas ----------


def list_jobs(db: Session, user: User, archived: bool = False) -> list[Job]:
    return _list(db, Job, user, archived, Job.id)


def create_job(db: Session, user: User, data: schemas.JobCreate) -> Job:
    job = Job(user_id=user.id, **data.model_dump())
    db.add(job)
    db.commit()
    return job


def update_job(db: Session, user: User, job_id: int, data: schemas.JobUpdate) -> Job:
    job = get_owned(db, Job, job_id, user.id)
    _update(job, data.changes())
    db.commit()
    return job


def delete_job(db: Session, user: User, job_id: int) -> None:
    db.delete(get_owned(db, Job, job_id, user.id))
    db.commit()
