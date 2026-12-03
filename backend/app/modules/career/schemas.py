import datetime as dt
from typing import Annotated, ClassVar

from pydantic import Field

from app.core.schemas import LongText, PatchSchema, Schema, Title, WebUrl
from app.modules.career.models import JobPriority, JobStatus, PostKind, PostStatus

Semester = Annotated[int, Field(ge=1, le=12)]


class PostCreate(Schema):
    title: Title
    kind: PostKind
    status: PostStatus = PostStatus.PLANNED
    planned_date: dt.date | None = None
    url: WebUrl | None = None
    body: LongText | None = None
    project_id: int | None = None
    phase_id: int | None = None


class PostUpdate(PatchSchema):
    non_nullable: ClassVar[frozenset[str]] = frozenset({"title", "kind", "status", "archived"})

    title: Title | None = None
    kind: PostKind | None = None
    status: PostStatus | None = None
    planned_date: dt.date | None = None
    url: WebUrl | None = None
    body: LongText | None = None
    project_id: int | None = None
    phase_id: int | None = None
    archived: bool | None = None


class PostRead(Schema):
    id: int
    title: str
    kind: PostKind
    status: PostStatus
    planned_date: dt.date | None
    url: str | None
    body: str | None
    project_id: int | None
    phase_id: int | None
    archived: bool


class PostSummary(Schema):
    id: int
    title: str
    status: PostStatus
    planned_date: dt.date | None


class JobCreate(Schema):
    company: Title
    role: Title
    priority: JobPriority = JobPriority.ALSO
    url: WebUrl | None = None
    min_semester: Semester | None = None
    status: JobStatus = JobStatus.NOT_APPLIED
    status_date: dt.date | None = None
    notes: LongText | None = None


class JobUpdate(PatchSchema):
    non_nullable: ClassVar[frozenset[str]] = frozenset({"company", "role", "priority", "status", "archived"})

    company: Title | None = None
    role: Title | None = None
    priority: JobPriority | None = None
    url: WebUrl | None = None
    min_semester: Semester | None = None
    status: JobStatus | None = None
    status_date: dt.date | None = None
    notes: LongText | None = None
    archived: bool | None = None


class JobRead(Schema):
    id: int
    company: str
    role: str
    priority: JobPriority
    url: str | None
    min_semester: int | None
    status: JobStatus
    status_date: dt.date | None
    notes: str | None
    archived: bool
