from fastapi import APIRouter, status

from app.core.database import Db
from app.modules.auth.dependencies import CurrentUser
from app.modules.catalog.service import get_owned
from app.modules.notes import schemas, service
from app.modules.notes.models import Note

router = APIRouter(tags=["Caderno e checklists"])
NO_CONTENT = status.HTTP_204_NO_CONTENT


@router.get("/notes", response_model=list[schemas.NoteSummary], response_model_exclude_none=False)
def list_notes(db: Db, user: CurrentUser, q: str | None = None, archived: bool = False):
    return service.list_notes(db, user, q, archived)


@router.post("/notes", response_model=schemas.NoteRead, status_code=status.HTTP_201_CREATED)
def create_note(data: schemas.NoteCreate, db: Db, user: CurrentUser):
    return service.create_note(db, user, data)


@router.get("/notes/{note_id}", response_model=schemas.NoteRead)
def read_note(note_id: int, db: Db, user: CurrentUser):
    return get_owned(db, Note, note_id, user.id)


@router.patch("/notes/{note_id}", response_model=schemas.NoteRead)
def update_note(note_id: int, data: schemas.NoteUpdate, db: Db, user: CurrentUser):
    return service.update_note(db, user, note_id, data)


@router.delete("/notes/{note_id}", status_code=NO_CONTENT)
def delete_note(note_id: int, db: Db, user: CurrentUser):
    service.delete_note(db, user, note_id)


@router.get("/checklist", response_model=list[schemas.ChecklistRead])
def list_items(scope: str, db: Db, user: CurrentUser):
    return service.list_items(db, user, scope)


@router.post("/checklist", response_model=schemas.ChecklistRead, status_code=status.HTTP_201_CREATED)
def create_item(data: schemas.ChecklistCreate, db: Db, user: CurrentUser):
    return service.create_item(db, user, data)


@router.patch("/checklist/{item_id}", response_model=schemas.ChecklistRead)
def update_item(item_id: int, data: schemas.ChecklistUpdate, db: Db, user: CurrentUser):
    return service.update_item(db, user, item_id, data)


@router.delete("/checklist/{item_id}", status_code=NO_CONTENT)
def delete_item(item_id: int, db: Db, user: CurrentUser):
    service.delete_item(db, user, item_id)
