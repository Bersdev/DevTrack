import datetime as dt
from typing import Annotated, ClassVar

from pydantic import Field, model_validator

from app.core.schemas import LongText, PatchSchema, Schema, Title
from app.modules.planning.models import PhaseStatus, Pipeline, PipelineStatus

Position = Annotated[int, Field(ge=0, le=1_000_000)]
PhaseNumber = Annotated[str, Field(min_length=1, max_length=10)]
Activity = Annotated[str, Field(min_length=1, max_length=60)]
WeeklyMinutes = Annotated[int, Field(ge=0, le=7 * 24 * 60)]


class _Period(Schema):
    @model_validator(mode="after")
    def _ordered(self):
        start, end = getattr(self, "start_date", None), getattr(self, "end_date", None)
        if start and end and end < start:
            raise ValueError("A data final não pode vir antes da inicial.")
        return self


# ---------- fases ----------


class PhaseCreate(_Period):
    number: PhaseNumber
    name: Title
    start_date: dt.date | None = None
    end_date: dt.date | None = None
    objective: LongText | None = None
    deliverable: LongText | None = None
    done_when: LongText | None = None
    status: PhaseStatus = PhaseStatus.NOT_STARTED


class PhaseUpdate(PatchSchema, _Period):
    non_nullable: ClassVar[frozenset[str]] = frozenset({"number", "name", "status", "position"})

    number: PhaseNumber | None = None
    name: Title | None = None
    start_date: dt.date | None = None
    end_date: dt.date | None = None
    objective: LongText | None = None
    deliverable: LongText | None = None
    done_when: LongText | None = None
    status: PhaseStatus | None = None
    position: Position | None = None


class PhaseRead(Schema):
    id: int
    number: str
    name: str
    start_date: dt.date | None
    end_date: dt.date | None
    duration_days: int | None
    objective: str | None
    deliverable: str | None
    done_when: str | None
    status: PhaseStatus
    position: int


# ---------- pipelines ----------


class PipelineCreate(_Period):
    pipeline: Pipeline
    title: Title
    status: PipelineStatus = PipelineStatus.PLANNED
    start_date: dt.date | None = None
    end_date: dt.date | None = None
    deliverable: LongText | None = None
    notes: LongText | None = None
    phase_id: int | None = None


class PipelineUpdate(PatchSchema, _Period):
    non_nullable: ClassVar[frozenset[str]] = frozenset({"pipeline", "title", "status", "position", "archived"})

    pipeline: Pipeline | None = None
    title: Title | None = None
    status: PipelineStatus | None = None
    start_date: dt.date | None = None
    end_date: dt.date | None = None
    deliverable: LongText | None = None
    notes: LongText | None = None
    phase_id: int | None = None
    position: Position | None = None
    archived: bool | None = None


class PipelineRead(Schema):
    id: int
    pipeline: Pipeline
    title: str
    status: PipelineStatus
    start_date: dt.date | None
    end_date: dt.date | None
    deliverable: str | None
    notes: str | None
    phase_id: int | None
    position: int
    archived: bool


# ---------- metas de horas ----------


class HourTargetCreate(_Period):
    activity: Activity
    weekly_minutes: WeeklyMinutes
    start_date: dt.date | None = None
    end_date: dt.date | None = None


class HourTargetUpdate(PatchSchema, _Period):
    non_nullable: ClassVar[frozenset[str]] = frozenset({"activity", "weekly_minutes", "position"})

    activity: Activity | None = None
    weekly_minutes: WeeklyMinutes | None = None
    start_date: dt.date | None = None
    end_date: dt.date | None = None
    position: Position | None = None


class HourTargetRead(Schema):
    id: int
    activity: str
    weekly_minutes: int
    start_date: dt.date | None
    end_date: dt.date | None
    position: int


class HoursRow(Schema):
    activity: str
    target_minutes: int
    logged_minutes: int


class HoursWeek(Schema):
    week_start: dt.date
    week_end: dt.date
    rows: list[HoursRow]
    unassigned_minutes: int
    total_target_minutes: int
    total_logged_minutes: int
