"""Importação do Notion para a conta da pessoa.

O pacote (JSON) é montado fora do app, a partir da exportação ou da leitura do Notion. Cada registro traz
uma chave de origem (`key`): reimportar o mesmo pacote não duplica nada e não sobrescreve o que a pessoa
já editou no DevTrack. Tudo é validado antes de gravar, e a gravação acontece numa única transação.
"""

import datetime as dt
from typing import Annotated

from pydantic import Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.database import utcnow
from app.core.enums import CourseRole, CourseStatus, ProjectStatus
from app.core.errors import ValidationFailed
from app.core.schemas import LongText, Schema, ShortText, Title, WebUrl
from app.modules.activity.service import record_activity
from app.modules.auth.models import User
from app.modules.career.models import Job, Post
from app.modules.career.schemas import JobCreate, PostCreate
from app.modules.catalog.models import Technology
from app.modules.catalog.service import get_or_create_many
from app.modules.goals.models import Goal
from app.modules.goals.schemas import GoalCreate
from app.modules.learning.models import Course, CourseWeek
from app.modules.learning.schemas import CourseHours, WeekStatus
from app.modules.notes import service as notes_service
from app.modules.notes.models import ChecklistItem, Note
from app.modules.notes.schemas import Body, Icon
from app.modules.planning import service as planning_service
from app.modules.planning.models import HourTarget, Phase, PipelineItem
from app.modules.planning.schemas import HourTargetCreate, PhaseCreate, PipelineCreate
from app.modules.projects.models import Project
from app.modules.projects.schemas import ProjectCreate

Key = Annotated[str, Field(min_length=1, max_length=70)]
ItemText = Annotated[str, Field(min_length=1, max_length=500)]


class NotionNote(Schema):
    key: Key
    title: Title
    icon: Icon | None = None
    body: Body = ""
    parent_key: Key | None = None


class NotionWeek(Schema):
    key: Key
    label: Title
    study_date: dt.date | None = None
    status: WeekStatus = "pending"
    lecture_done: bool = False
    pset_done: bool = False
    reviewed: bool = False
    note_key: Key | None = None


class NotionCourse(Schema):
    title: Title
    provider: ShortText | None = None
    url: WebUrl | None = None
    status: CourseStatus = CourseStatus.PLANNED
    description: LongText | None = None
    role: CourseRole | None = None
    cost: ShortText | None = None
    language: ShortText | None = None
    hours: CourseHours | None = None
    why_watch: LongText | None = None
    phase_key: Key | None = None
    weeks: Annotated[list[NotionWeek], Field(max_length=100)] = []


class NotionChecklist(Schema):
    key: Key
    scope: Annotated[str, Field(min_length=1, max_length=40)]
    text: ItemText
    done: bool = False


# Os registros do plano reaproveitam as regras de criação do próprio app. As ligações vêm por chave
# (`phase_key`) ou por nome (`project`), nunca por id: ids do pacote não valem nesta conta.


class NotionPhase(PhaseCreate):
    key: Key


class NotionPipelineItem(PipelineCreate):
    key: Key
    phase_id: None = None
    phase_key: Key | None = None


class NotionHourTarget(HourTargetCreate):
    key: Key


class NotionProject(ProjectCreate):
    phase_id: None = None
    phase_key: Key | None = None


class NotionPost(PostCreate):
    key: Key
    project_id: None = None
    phase_id: None = None
    project: Title | None = None
    phase_key: Key | None = None


class NotionJob(JobCreate):
    key: Key


class NotionPackage(Schema):
    notes: Annotated[list[NotionNote], Field(max_length=500)] = []
    courses: Annotated[list[NotionCourse], Field(max_length=100)] = []
    checklists: Annotated[list[NotionChecklist], Field(max_length=500)] = []
    phases: Annotated[list[NotionPhase], Field(max_length=100)] = []
    pipeline: Annotated[list[NotionPipelineItem], Field(max_length=500)] = []
    hour_targets: Annotated[list[NotionHourTarget], Field(max_length=100)] = []
    projects: Annotated[list[NotionProject], Field(max_length=200)] = []
    posts: Annotated[list[NotionPost], Field(max_length=500)] = []
    jobs: Annotated[list[NotionJob], Field(max_length=500)] = []
    goals: Annotated[list[GoalCreate], Field(max_length=100)] = []
    dry_run: bool = False


class Counts(Schema):
    notes: int = 0
    courses: int = 0
    weeks: int = 0
    checklist: int = 0
    phases: int = 0
    pipeline: int = 0
    hour_targets: int = 0
    posts: int = 0
    jobs: int = 0
    goals: int = 0
    projects: int = 0


class NotionResult(Schema):
    dry_run: bool
    created: Counts
    skipped: Counts


def _source(key: str) -> str:
    return f"notion:{key}"


def _existing(db: Session, model, user: User) -> dict[str, object]:
    rows = db.scalars(select(model).where(model.user_id == user.id, model.source_key.is_not(None)))
    return {row.source_key: row for row in rows}


def _validate(package: NotionPackage) -> None:
    keys = [note.key for note in package.notes]
    if len(keys) != len(set(keys)):
        raise ValidationFailed("Há páginas repetidas no pacote.")
    known = set(keys)
    for note in package.notes:
        if note.parent_key and note.parent_key not in known:
            raise ValidationFailed(f'A página "{note.title}" está dentro de uma página que não veio no pacote.')
    # Segue a corrente de páginas mães de cada página: se voltar a uma já vista, há um ciclo.
    parent_of = {note.key: note.parent_key for note in package.notes}
    for note in package.notes:
        seen = {note.key}
        current = note.parent_key
        while current:
            if current in seen:
                raise ValidationFailed(f'A página "{note.title}" acaba dentro dela mesma: as páginas mães formam um ciclo.')
            seen.add(current)
            current = parent_of.get(current)
    for course in package.courses:
        for week in course.weeks:
            if week.note_key and week.note_key not in known:
                raise ValidationFailed(f'A semana "{week.label}" aponta para uma página que não veio no pacote.')

    for name, items in (("fases", package.phases), ("itens de pipeline", package.pipeline), ("metas de horas", package.hour_targets), ("posts", package.posts), ("vagas", package.jobs)):
        item_keys = [item.key for item in items]
        if len(item_keys) != len(set(item_keys)):
            raise ValidationFailed(f"Há {name} repetidos no pacote.")
    phase_keys = {phase.key for phase in package.phases}
    for item in [*package.courses, *package.pipeline, *package.projects, *package.posts]:
        if item.phase_key and item.phase_key not in phase_keys:
            label = getattr(item, "title", None) or getattr(item, "name", "")
            raise ValidationFailed(f'"{label}" aponta para uma fase que não veio no pacote.')


def _by_name(db: Session, model, column, user: User, value: str):
    """Registro da pessoa com o mesmo nome, sem diferenciar maiúsculas (cursos, projetos e metas não têm chave)."""
    return db.scalar(select(model).where(model.user_id == user.id, func.lower(column) == value.lower()).limit(1))


def _keyed(db: Session, user: User, model, items, build, created: Counts, skipped: Counts, field: str) -> dict[str, object]:
    """Cria os registros com chave que ainda não existem; devolve todos (novos e antigos) pela chave de origem."""
    existing = _existing(db, model, user)
    for position, item in enumerate(items):
        source = _source(item.key)
        if source in existing:
            setattr(skipped, field, getattr(skipped, field) + 1)
            continue
        record = build(item, position)
        record.user_id = user.id
        record.source_key = source
        db.add(record)
        existing[source] = record
        setattr(created, field, getattr(created, field) + 1)
    db.flush()
    return existing


def import_package(db: Session, user: User, package: NotionPackage) -> dict:
    _validate(package)
    created, skipped = Counts(), Counts()

    # Páginas: primeiro cria todas, depois liga cada uma à página mãe.
    notes = _existing(db, Note, user)
    new_notes: list[tuple[Note, NotionNote]] = []
    for index, item in enumerate(package.notes):
        source = _source(item.key)
        if source in notes:
            skipped.notes += 1
            continue
        note = Note(user_id=user.id, title=item.title, icon=item.icon, body=item.body, position=index, source_key=source)
        db.add(note)
        notes[source] = note
        new_notes.append((note, item))
        created.notes += 1
    db.flush()
    # Só as páginas novas recebem a página mãe; as que já existiam ficam onde a pessoa as deixou.
    for note, item in new_notes:
        if item.parent_key:
            note.parent_id = notes[_source(item.parent_key)].id
    db.flush()

    # Fases primeiro: cursos, itens, projetos e posts apontam para elas.
    phases = _keyed(
        db, user, Phase, package.phases,
        lambda item, position: Phase(position=position, **item.model_dump(exclude={"key"})),
        created, skipped, "phases",
    )

    def phase_id(key: str | None) -> int | None:
        return phases[_source(key)].id if key else None

    def build_item(item: NotionPipelineItem, position: int) -> PipelineItem:
        record = PipelineItem(position=position, phase_id=phase_id(item.phase_key), **item.model_dump(exclude={"key", "phase_key", "phase_id"}))
        record.user_id = user.id
        planning_service._check_item(db, user, record)  # entrega e datas do Estudo livre; um ativo por pipeline
        return record

    existing_items = _existing(db, PipelineItem, user)
    for position, item in enumerate(package.pipeline):
        source = _source(item.key)
        if source in existing_items:
            skipped.pipeline += 1
            continue
        record = build_item(item, position)
        record.source_key = source
        db.add(record)
        db.flush()  # o próximo item ativo do mesmo pipeline já enxerga este
        existing_items[source] = record
        created.pipeline += 1

    _keyed(
        db, user, HourTarget, package.hour_targets,
        lambda item, position: HourTarget(position=position, **item.model_dump(exclude={"key"})),
        created, skipped, "hour_targets",
    )

    for item in package.projects:
        if _by_name(db, Project, Project.name, user, item.name):
            skipped.projects += 1
            continue
        data = item.model_dump(exclude={"phase_key", "phase_id", "technologies"})
        project = Project(user_id=user.id, phase_id=phase_id(item.phase_key), **data)
        project.technologies = get_or_create_many(db, Technology, user.id, item.technologies)
        if item.status == ProjectStatus.COMPLETED:
            project.completed_at = utcnow()
        db.add(project)
        db.flush()
        created.projects += 1

    def build_post(item: NotionPost, position: int) -> Post:
        project = _by_name(db, Project, Project.name, user, item.project) if item.project else None
        if item.project and project is None:
            raise ValidationFailed(f'O post "{item.title}" aponta para o projeto "{item.project}", que não existe.')
        data = item.model_dump(exclude={"key", "project", "project_id", "phase_key", "phase_id"})
        return Post(project_id=project.id if project else None, phase_id=phase_id(item.phase_key), **data)

    _keyed(db, user, Post, package.posts, build_post, created, skipped, "posts")
    _keyed(db, user, Job, package.jobs, lambda item, position: Job(**item.model_dump(exclude={"key"})), created, skipped, "jobs")

    for item in package.goals:
        if _by_name(db, Goal, Goal.title, user, item.title):
            skipped.goals += 1
            continue
        db.add(Goal(user_id=user.id, **item.model_dump()))
        created.goals += 1

    weeks = _existing(db, CourseWeek, user)
    for item in package.courses:
        course = _by_name(db, Course, Course.title, user, item.title)
        if course is None:
            data = item.model_dump(exclude={"weeks", "phase_key"})
            course = Course(user_id=user.id, phase_id=phase_id(item.phase_key), **data)
            if item.status == CourseStatus.COMPLETED:
                course.completed_at = utcnow()
            db.add(course)
            db.flush()
            created.courses += 1
        else:
            skipped.courses += 1
        for position, week in enumerate(item.weeks):
            source = _source(week.key)
            if source in weeks:
                skipped.weeks += 1
                continue
            note_id = notes[_source(week.note_key)].id if week.note_key else None
            data = week.model_dump(exclude={"key", "note_key"})
            db.add(CourseWeek(user_id=user.id, course_id=course.id, position=position, note_id=note_id, source_key=source, **data))
            created.weeks += 1

    items = _existing(db, ChecklistItem, user)
    for position, item in enumerate(package.checklists):
        source = _source(item.key)
        if source in items:
            skipped.checklist += 1
            continue
        notes_service.check_scope(db, user, item.scope)
        db.add(
            ChecklistItem(user_id=user.id, scope=item.scope, text=item.text, position=position, done_at=utcnow() if item.done else None, source_key=source)
        )
        created.checklist += 1

    if package.dry_run:
        db.rollback()
    else:
        total = sum(created.model_dump().values())
        record_activity(db, user.id, "notion_imported", f"Importação do Notion: {total} registros")
        db.commit()
    return {"dry_run": package.dry_run, "created": created, "skipped": skipped}
