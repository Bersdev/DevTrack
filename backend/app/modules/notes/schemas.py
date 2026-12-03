import datetime as dt
from typing import Annotated, ClassVar

from pydantic import Field

from app.core.schemas import PatchSchema, Schema, Title

Body = Annotated[str, Field(max_length=200_000)]
Icon = Annotated[str, Field(max_length=16)]
Position = Annotated[int, Field(ge=0, le=1_000_000)]
ItemText = Annotated[str, Field(min_length=1, max_length=500)]
Scope = Annotated[str, Field(min_length=1, max_length=40)]


class NoteCreate(Schema):
    title: Title
    body: Body = ""
    icon: Icon | None = None
    parent_id: int | None = None


class NoteUpdate(PatchSchema):
    non_nullable: ClassVar[frozenset[str]] = frozenset({"title", "body", "position", "archived"})

    title: Title | None = None
    body: Body | None = None
    icon: Icon | None = None
    parent_id: int | None = None
    position: Position | None = None
    archived: bool | None = None


class NoteSummary(Schema):
    id: int
    title: str
    icon: str | None
    parent_id: int | None
    position: int
    archived: bool
    updated_at: dt.datetime
    # Trecho do texto onde a busca encontrou o termo.
    snippet: str | None = None


class NoteRead(NoteSummary):
    body: str
    created_at: dt.datetime


class ChecklistCreate(Schema):
    scope: Scope
    text: ItemText


class ChecklistUpdate(PatchSchema):
    non_nullable: ClassVar[frozenset[str]] = frozenset({"text", "done", "position"})

    text: ItemText | None = None
    done: bool | None = None
    position: Position | None = None


class ChecklistRead(Schema):
    id: int
    scope: str
    text: str
    done: bool
    position: int
