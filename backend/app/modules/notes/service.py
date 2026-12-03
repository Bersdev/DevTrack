import re
import unicodedata
from datetime import date

from sqlalchemy import delete, func, select, update
from sqlalchemy.orm import Session

from app.core.database import utcnow
from app.core.errors import ValidationFailed
from app.modules.auth.models import User
from app.modules.catalog.service import get_owned
from app.modules.notes import schemas
from app.modules.notes.models import ChecklistItem, Note


def normalize(text: str) -> str:
    """Sem acentos e em minúsculas: "Memória" e "memoria" ficam iguais."""
    return "".join(c for c in unicodedata.normalize("NFD", text) if unicodedata.category(c) != "Mn").casefold()


def _next_position(db: Session, model, *conditions) -> int:
    return db.scalar(select(func.coalesce(func.max(model.position) + 1, 0)).where(*conditions))


# ---------- notas ----------


def _check_parent(db: Session, user: User, note: Note | None, parent_id: int | None) -> None:
    """A página mãe precisa ser da pessoa e não pode ficar dentro dela mesma."""
    if parent_id is None:
        return
    parent = get_owned(db, Note, parent_id, user.id)
    # `seen` impede laço infinito se o banco já tiver um ciclo gravado (dado corrompido).
    seen: set[int] = set()
    while parent is not None:
        if (note is not None and parent.id == note.id) or parent.id in seen:
            raise ValidationFailed("Uma página não pode ficar dentro dela mesma nem de uma subpágina sua.")
        seen.add(parent.id)
        parent = db.get(Note, parent.parent_id) if parent.parent_id else None


def create_note(db: Session, user: User, data: schemas.NoteCreate) -> Note:
    _check_parent(db, user, None, data.parent_id)
    position = _next_position(db, Note, Note.user_id == user.id, Note.parent_id.is_(None) if data.parent_id is None else Note.parent_id == data.parent_id)
    note = Note(user_id=user.id, position=position, **data.model_dump())
    db.add(note)
    db.commit()
    return note


def update_note(db: Session, user: User, note_id: int, data: schemas.NoteUpdate) -> Note:
    note = get_owned(db, Note, note_id, user.id)
    changes = data.changes()
    if "parent_id" in changes:
        _check_parent(db, user, note, changes["parent_id"])
    archived = changes.pop("archived", None)
    if archived is not None:
        note.archived_at = (note.archived_at or utcnow()) if archived else None
    for field, value in changes.items():
        setattr(note, field, value)
    db.commit()
    return note


def delete_note(db: Session, user: User, note_id: int) -> None:
    note = get_owned(db, Note, note_id, user.id)
    # As subpáginas sobem um nível em vez de serem apagadas junto.
    db.execute(update(Note).where(Note.user_id == user.id, Note.parent_id == note.id).values(parent_id=note.parent_id))
    db.execute(delete(ChecklistItem).where(ChecklistItem.user_id == user.id, ChecklistItem.scope == f"note:{note.id}"))
    from app.modules.learning.models import CourseWeek  # evita importação circular

    db.execute(update(CourseWeek).where(CourseWeek.user_id == user.id, CourseWeek.note_id == note.id).values(note_id=None))
    db.delete(note)
    db.commit()


def _snippet(text: str, needle: str, size: int = 160) -> str | None:
    index = normalize(text).find(needle)
    if index < 0:
        return None
    start = max(0, index - size // 3)
    piece = " ".join(text[start : start + size].split())
    return ("…" if start else "") + piece + ("…" if start + size < len(text) else "")


def list_notes(db: Session, user: User, q: str | None = None, archived: bool = False) -> list[dict]:
    query = select(Note).where(Note.user_id == user.id)
    query = query.where(Note.archived_at.is_not(None) if archived else Note.archived_at.is_(None))
    notes = db.scalars(query.order_by(Note.position, Note.id)).all()
    result = []
    needle = normalize(q.strip()) if q and q.strip() else None
    for note in notes:
        item = schemas.NoteSummary.model_validate(note).model_dump()
        if needle:
            in_title = needle in normalize(note.title)
            snippet = _snippet(note.body, needle)
            if not in_title and snippet is None:
                continue
            item["snippet"] = snippet
        result.append(item)
    return result


# ---------- checklists ----------

_WEEK = re.compile(r"^week:(\d{4}-\d{2}-\d{2})$")
_NOTE = re.compile(r"^note:(\d{1,12})$")


def check_scope(db: Session, user: User, scope: str) -> None:
    week = _WEEK.match(scope)
    if week:
        try:
            day = date.fromisoformat(week.group(1))
        except ValueError:
            raise ValidationFailed("Data inválida no checklist.") from None
        if day.weekday() != 0:
            raise ValidationFailed("O checklist semanal começa numa segunda-feira.")
        return
    note = _NOTE.match(scope)
    if note:
        get_owned(db, Note, int(note.group(1)), user.id)
        return
    raise ValidationFailed("Lista de checklist desconhecida.")


def list_items(db: Session, user: User, scope: str) -> list[ChecklistItem]:
    query = select(ChecklistItem).where(ChecklistItem.user_id == user.id, ChecklistItem.scope == scope)
    return list(db.scalars(query.order_by(ChecklistItem.position, ChecklistItem.id)))


def create_item(db: Session, user: User, data: schemas.ChecklistCreate) -> ChecklistItem:
    check_scope(db, user, data.scope)
    position = _next_position(db, ChecklistItem, ChecklistItem.user_id == user.id, ChecklistItem.scope == data.scope)
    item = ChecklistItem(user_id=user.id, scope=data.scope, text=data.text, position=position)
    db.add(item)
    db.commit()
    return item


def update_item(db: Session, user: User, item_id: int, data: schemas.ChecklistUpdate) -> ChecklistItem:
    item = get_owned(db, ChecklistItem, item_id, user.id)
    changes = data.changes()
    done = changes.pop("done", None)
    if done is not None:
        item.done_at = (item.done_at or utcnow()) if done else None
    for field, value in changes.items():
        setattr(item, field, value)
    db.commit()
    return item


def delete_item(db: Session, user: User, item_id: int) -> None:
    db.delete(get_owned(db, ChecklistItem, item_id, user.id))
    db.commit()
