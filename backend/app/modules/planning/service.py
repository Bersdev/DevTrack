from datetime import date, timedelta

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.core.database import utcnow
from app.core.errors import ValidationFailed
from app.modules.auth.models import User
from app.modules.catalog.service import get_owned
from app.modules.notes.service import normalize
from app.modules.planning import schemas
from app.modules.planning.models import HourTarget, Phase, Pipeline, PipelineItem, PipelineStatus
from app.modules.study_sessions.models import StudySession

PIPELINE_NAMES = {
    Pipeline.TECHNOLOGY: "Tecnologias",
    Pipeline.BOOK: "Livros",
    Pipeline.ACADEMIC: "Acadêmica",
    Pipeline.FREE_STUDY: "Estudo livre",
    Pipeline.PROJECT: "Projetos",
}


def _next_position(db: Session, model, user: User) -> int:
    return db.scalar(select(func.coalesce(func.max(model.position) + 1, 0)).where(model.user_id == user.id))


def _check_period(record) -> None:
    """Confere o período depois de juntar o que já estava gravado com o que chegou."""
    if record.start_date and record.end_date and record.end_date < record.start_date:
        raise ValidationFailed("A data final não pode vir antes da inicial.")


def _apply(record, changes: dict) -> None:
    for field, value in changes.items():
        setattr(record, field, value)
    _check_period(record)


# ---------- fases ----------


def list_phases(db: Session, user: User) -> list[Phase]:
    return list(db.scalars(select(Phase).where(Phase.user_id == user.id).order_by(Phase.position, Phase.id)))


def create_phase(db: Session, user: User, data: schemas.PhaseCreate) -> Phase:
    phase = Phase(user_id=user.id, position=_next_position(db, Phase, user), **data.model_dump())
    db.add(phase)
    db.commit()
    return phase


def update_phase(db: Session, user: User, phase_id: int, data: schemas.PhaseUpdate) -> Phase:
    phase = get_owned(db, Phase, phase_id, user.id)
    _apply(phase, data.changes())
    db.commit()
    return phase


def delete_phase(db: Session, user: User, phase_id: int) -> None:
    phase = get_owned(db, Phase, phase_id, user.id)
    # O que estava ligado à fase continua existindo, só fica sem fase.
    from app.modules.career.models import Post  # importação local: evita ciclo entre módulos
    from app.modules.learning.models import Course
    from app.modules.projects.models import Project

    for model in (PipelineItem, Post, Course, Project):
        db.execute(update(model).where(model.user_id == user.id, model.phase_id == phase.id).values(phase_id=None))
    db.delete(phase)
    db.commit()


# ---------- pipelines ----------


def _check_item(db: Session, user: User, item: PipelineItem) -> None:
    if item.pipeline == Pipeline.FREE_STUDY and (item.deliverable or item.start_date or item.end_date):
        raise ValidationFailed("Estudo livre não tem meta nem cronograma: deixe a entrega e as datas vazias.")
    if item.phase_id is not None:
        get_owned(db, Phase, item.phase_id, user.id)
    if item.status == PipelineStatus.ACTIVE and item.archived_at is None:
        query = select(PipelineItem).where(
            PipelineItem.user_id == user.id,
            PipelineItem.pipeline == item.pipeline,
            PipelineItem.status == PipelineStatus.ACTIVE,
            PipelineItem.archived_at.is_(None),
        )
        if item.id is not None:
            query = query.where(PipelineItem.id != item.id)
        other = db.scalar(query.limit(1))
        if other is not None:
            raise ValidationFailed(
                f'Já existe um item ativo em {PIPELINE_NAMES[item.pipeline]}: "{other.title}". Conclua esse antes de ativar outro.'
            )


def list_items(db: Session, user: User, archived: bool = False) -> list[PipelineItem]:
    query = select(PipelineItem).where(PipelineItem.user_id == user.id)
    query = query.where(PipelineItem.archived_at.is_not(None) if archived else PipelineItem.archived_at.is_(None))
    return list(db.scalars(query.order_by(PipelineItem.position, PipelineItem.id)))


def create_item(db: Session, user: User, data: schemas.PipelineCreate) -> PipelineItem:
    item = PipelineItem(user_id=user.id, position=_next_position(db, PipelineItem, user), **data.model_dump())
    with db.no_autoflush:
        _check_item(db, user, item)
    db.add(item)
    db.commit()
    return item


def update_item(db: Session, user: User, item_id: int, data: schemas.PipelineUpdate) -> PipelineItem:
    item = get_owned(db, PipelineItem, item_id, user.id)
    changes = data.changes()
    archived = changes.pop("archived", None)
    with db.no_autoflush:
        if archived is not None:
            item.archived_at = (item.archived_at or utcnow()) if archived else None
        _apply(item, changes)
        _check_item(db, user, item)
    db.commit()
    return item


def delete_item(db: Session, user: User, item_id: int) -> None:
    db.delete(get_owned(db, PipelineItem, item_id, user.id))
    db.commit()


# ---------- metas de horas ----------


def list_targets(db: Session, user: User) -> list[HourTarget]:
    query = select(HourTarget).where(HourTarget.user_id == user.id)
    return list(db.scalars(query.order_by(HourTarget.position, HourTarget.id)))


def create_target(db: Session, user: User, data: schemas.HourTargetCreate) -> HourTarget:
    target = HourTarget(user_id=user.id, position=_next_position(db, HourTarget, user), **data.model_dump())
    db.add(target)
    db.commit()
    return target


def update_target(db: Session, user: User, target_id: int, data: schemas.HourTargetUpdate) -> HourTarget:
    target = get_owned(db, HourTarget, target_id, user.id)
    _apply(target, data.changes())
    db.commit()
    return target


def delete_target(db: Session, user: User, target_id: int) -> None:
    db.delete(get_owned(db, HourTarget, target_id, user.id))
    db.commit()


def _active(target: HourTarget, start: date, end: date) -> bool:
    return (target.start_date is None or target.start_date <= end) and (target.end_date is None or target.end_date >= start)


def hours_week(db: Session, user: User, week_start: date) -> dict:
    """Meta de cada atividade na semana comparada com os minutos registrados nas sessões."""
    if week_start.weekday() != 0:
        raise ValidationFailed("A semana começa numa segunda-feira.")
    week_end = week_start + timedelta(days=6)

    # Se duas metas da mesma atividade valem na semana, fica a que começou por último.
    targets: dict[str, HourTarget] = {}
    for target in list_targets(db, user):
        if not _active(target, week_start, week_end):
            continue
        key = normalize(target.activity)
        current = targets.get(key)
        if current is None or (target.start_date or date.min) >= (current.start_date or date.min):
            targets[key] = target

    sessions = db.execute(
        select(StudySession.activity, func.sum(StudySession.duration_minutes))
        .where(StudySession.user_id == user.id, StudySession.study_date >= week_start, StudySession.study_date <= week_end)
        .group_by(StudySession.activity)
    ).all()
    logged: dict[str, int] = {}
    labels: dict[str, str] = {}
    unassigned = 0
    for activity, minutes in sessions:
        if not activity:
            unassigned += minutes
            continue
        key = normalize(activity)
        logged[key] = logged.get(key, 0) + minutes
        labels.setdefault(key, activity)

    rows = []
    for key, target in targets.items():
        if target.weekly_minutes or logged.get(key):
            rows.append({"activity": target.activity, "target_minutes": target.weekly_minutes, "logged_minutes": logged.get(key, 0)})
    # Atividades registradas sem meta naquela semana também aparecem, com meta zero.
    for key, minutes in logged.items():
        if key not in targets:
            rows.append({"activity": labels[key], "target_minutes": 0, "logged_minutes": minutes})

    return {
        "week_start": week_start,
        "week_end": week_end,
        "rows": rows,
        "unassigned_minutes": unassigned,
        "total_target_minutes": sum(row["target_minutes"] for row in rows),
        "total_logged_minutes": sum(row["logged_minutes"] for row in rows) + unassigned,
    }
