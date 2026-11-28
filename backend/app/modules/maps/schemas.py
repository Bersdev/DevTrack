import datetime as dt
from typing import Annotated, Literal

from pydantic import Field

from app.core.schemas import LongText, Schema, Title

Status = Literal["pending", "learning", "done", "skipped"]


class MapImport(Schema):
    content: Annotated[str, Field(min_length=1, max_length=2_000_000)]
    title: Title | None = None


class MapUpdate(Schema):
    title: Title


class NodeUpdate(Schema):
    status: Status | None = None
    notes: LongText | None = None


class Progress(Schema):
    total: int
    done: int
    learning: int
    skipped: int
    percent: int


class MapRead(Schema):
    id: int
    title: str
    source: str
    created_at: dt.datetime
    progress: Progress


class NodeState(Schema):
    id: str
    status: Status
    notes: str | None


class MapDetail(MapRead):
    graph: dict
    nodes_state: list[NodeState]
