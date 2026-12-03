from datetime import date, datetime
from typing import Annotated, ClassVar, Literal

from pydantic import Field

from app.core.enums import CourseRole, CourseStatus
from app.core.schemas import LongText, PatchSchema, Schema, ShortText, Title, WebUrl

TechnologyName = Annotated[str, Field(min_length=1, max_length=60)]


# Carga horária estimada do curso, em horas inteiras.
CourseHours = Annotated[int, Field(ge=0, le=5000)]


class CourseCreate(Schema):
    title: Title
    provider: ShortText | None = None
    url: WebUrl | None = None
    status: CourseStatus = CourseStatus.PLANNED
    start_date: date | None = None
    target_date: date | None = None
    technology: TechnologyName | None = None
    description: LongText | None = None
    role: CourseRole | None = None
    cost: ShortText | None = None
    language: ShortText | None = None
    hours: CourseHours | None = None
    why_watch: LongText | None = None
    phase_id: int | None = None


class CourseUpdate(PatchSchema):
    non_nullable: ClassVar[frozenset[str]] = frozenset({"title", "status"})

    title: Title | None = None
    provider: ShortText | None = None
    url: WebUrl | None = None
    status: CourseStatus | None = None
    start_date: date | None = None
    target_date: date | None = None
    technology: TechnologyName | None = None
    description: LongText | None = None
    role: CourseRole | None = None
    cost: ShortText | None = None
    language: ShortText | None = None
    hours: CourseHours | None = None
    why_watch: LongText | None = None
    phase_id: int | None = None


class CourseRead(Schema):
    id: int
    title: str
    provider: str | None
    url: str | None
    status: CourseStatus
    start_date: date | None
    target_date: date | None
    completed_at: datetime | None
    technology: str | None = Field(validation_alias="technology_name")
    description: str | None
    role: CourseRole | None
    cost: str | None
    language: str | None
    hours: int | None
    why_watch: str | None
    phase_id: int | None
    total_videos: int
    completed_videos: int
    total_minutes: int
    completed_minutes: int
    progress_percent: int
    thumbnail_url: str | None


# ---------- Biblioteca: vídeos ----------

VideoMinutes = Annotated[int, Field(ge=0, le=1440)]


class VideoCreate(Schema):
    url: Annotated[str, Field(min_length=1, max_length=500)]
    title: Title | None = None
    duration_minutes: VideoMinutes | None = None


class VideoUpdate(PatchSchema):
    non_nullable: ClassVar[frozenset[str]] = frozenset({"title", "duration_minutes", "position", "completed", "last_position_seconds"})

    title: Title | None = None
    duration_minutes: VideoMinutes | None = None
    position: Annotated[int, Field(ge=0, le=10_000)] | None = None
    completed: bool | None = None
    last_position_seconds: Annotated[int, Field(ge=0, le=86_400)] | None = None


class VideoRead(Schema):
    id: int
    course_id: int
    youtube_id: str
    title: str
    duration_minutes: int
    position: int
    completed_at: datetime | None
    last_position_seconds: int
    last_watched_at: datetime | None
    thumbnail_url: str


class CourseDetail(CourseRead):
    videos: list[VideoRead]


class PlaylistImport(Schema):
    url: Annotated[str, Field(min_length=1, max_length=500)]
    technology: TechnologyName | None = None
    title: Title | None = None


class LibraryGroup(Schema):
    technology: str
    courses: int
    total_videos: int
    completed_videos: int
    total_minutes: int
    completed_minutes: int
    progress_percent: int


class PerformanceTechnology(Schema):
    technology: str
    videos: int
    minutes: int


class PerformanceDay(Schema):
    date: date
    videos: int
    minutes: int


class PerformancePrevious(Schema):
    videos: int
    minutes: int


class PerformanceRead(Schema):
    days: int
    videos: int
    minutes: int
    study_minutes: int
    previous: PerformancePrevious
    by_technology: list[PerformanceTechnology]
    daily: list[PerformanceDay]


class ContinueRead(Schema):
    course: CourseRead
    video: VideoRead


class PathCreate(Schema):
    title: Title
    description: LongText | None = None
    technology: TechnologyName | None = None
    start_date: date | None = None
    target_date: date | None = None


class PathImport(Schema):
    title: Title
    technology: TechnologyName | None = None
    # Cerca de 300 KB: sobra para 500 conteúdos com notas.
    content: Annotated[str, Field(max_length=300_000)]


class PathUpdate(PatchSchema):
    non_nullable: ClassVar[frozenset[str]] = frozenset({"title"})

    title: Title | None = None
    description: LongText | None = None
    technology: TechnologyName | None = None
    start_date: date | None = None
    target_date: date | None = None


class StageCreate(Schema):
    title: Title


class StageUpdate(PatchSchema):
    non_nullable: ClassVar[frozenset[str]] = frozenset({"title"})

    title: Title | None = None


class ItemCreate(Schema):
    title: Title
    url: WebUrl | None = None
    notes: LongText | None = None
    course_id: int | None = None


class ItemUpdate(PatchSchema):
    non_nullable: ClassVar[frozenset[str]] = frozenset({"title", "completed"})

    title: Title | None = None
    url: WebUrl | None = None
    notes: LongText | None = None
    course_id: int | None = None
    completed: bool | None = None


class ItemRead(Schema):
    id: int
    title: str
    url: str | None
    notes: str | None
    course_id: int | None
    course_title: str | None
    completed_at: datetime | None


class StageRead(Schema):
    id: int
    title: str
    items: list[ItemRead]


class PathRead(Schema):
    id: int
    title: str
    description: str | None
    technology: str | None = Field(validation_alias="technology_name")
    start_date: date | None
    target_date: date | None
    total_items: int
    completed_items: int
    progress_percent: int


class PathDetail(PathRead):
    stages: list[StageRead]


# ---------- Semanas de um curso (CS50) ----------

WeekStatus = Literal["pending", "in_progress", "done"]


class WeekCreate(Schema):
    label: Title
    study_date: date | None = None
    status: WeekStatus = "pending"
    note_id: int | None = None


class WeekUpdate(PatchSchema):
    non_nullable: ClassVar[frozenset[str]] = frozenset(
        {"label", "status", "position", "lecture_done", "pset_done", "reviewed"}
    )

    label: Title | None = None
    study_date: date | None = None
    status: WeekStatus | None = None
    position: Annotated[int, Field(ge=0, le=10_000)] | None = None
    lecture_done: bool | None = None
    pset_done: bool | None = None
    reviewed: bool | None = None
    note_id: int | None = None


class WeekRead(Schema):
    id: int
    course_id: int
    label: str
    position: int
    study_date: date | None
    status: WeekStatus
    lecture_done: bool
    pset_done: bool
    reviewed: bool
    note_id: int | None
