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
from app.core.enums import CourseStatus
from app.core.errors import ValidationFailed
from app.core.schemas import LongText, Schema, ShortText, Title, WebUrl
from app.modules.activity.service import record_activity
from app.modules.auth.models import User
from app.modules.learning.models import Course, CourseWeek
from app.modules.learning.schemas import WeekStatus
from app.modules.notes import service as notes_service
from app.modules.notes.models import ChecklistItem, Note
from app.modules.notes.schemas import Body, Icon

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
    weeks: Annotated[list[NotionWeek], Field(max_length=100)] = []


class NotionChecklist(Schema):
    key: Key
    scope: Annotated[str, Field(min_length=1, max_length=40)]
    text: ItemText
    done: bool = False


class NotionPackage(Schema):
    notes: Annotated[list[NotionNote], Field(max_length=500)] = []
    courses: Annotated[list[NotionCourse], Field(max_length=100)] = []
    checklists: Annotated[list[NotionChecklist], Field(max_length=500)] = []
    dry_run: bool = False


class Counts(Schema):
    notes: int = 0
    courses: int = 0
    weeks: int = 0
    checklist: int = 0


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

    weeks = _existing(db, CourseWeek, user)
    for item in package.courses:
        course = db.scalar(select(Course).where(Course.user_id == user.id, func.lower(Course.title) == item.title.lower()))
        if course is None:
            course = Course(user_id=user.id, title=item.title, provider=item.provider, url=item.url, status=item.status, description=item.description)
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
        total = created.notes + created.courses + created.weeks + created.checklist
        record_activity(db, user.id, "notion_imported", f"Importação do Notion: {total} registros")
        db.commit()
    return {"dry_run": package.dry_run, "created": created, "skipped": skipped}
