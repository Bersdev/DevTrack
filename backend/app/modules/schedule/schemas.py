import datetime as dt
from typing import Annotated

from typing import ClassVar

from pydantic import Field, model_validator

from app.core.schemas import PatchSchema, Schema, Title

PlannedMinutes = Annotated[int, Field(ge=1, le=1440)]


class ScheduleCreate(Schema):
    date: dt.date
    video_id: int | None = None
    title: Title | None = None
    planned_minutes: PlannedMinutes | None = None

    @model_validator(mode="after")
    def _video_or_title(self):
        if (self.video_id is None) == (self.title is None):
            raise ValueError("Informe um vídeo ou um título, não os dois.")
        if self.video_id is None and self.planned_minutes is None:
            raise ValueError("Informe a duração prevista da atividade.")
        return self


class ScheduleUpdate(PatchSchema):
    non_nullable: ClassVar[frozenset[str]] = frozenset({"date", "planned_minutes", "done"})

    date: dt.date | None = None
    planned_minutes: PlannedMinutes | None = None
    done: bool | None = None


class ScheduleRead(Schema):
    id: int
    date: dt.date = Field(validation_alias="plan_date")
    kind: str
    title: str = Field(validation_alias="display_title")
    planned_minutes: int
    done: bool
    video_id: int | None
    course_id: int | None
    thumbnail_url: str | None
    map_id: int | None
    node_id: str | None


class ScheduleDay(Schema):
    date: dt.date
    items: list[ScheduleRead]
    planned_minutes: int
    done_minutes: int
    percent: int


class ScheduleWeek(Schema):
    week_start: dt.date
    week_end: dt.date
    days: list[ScheduleDay]
    planned_minutes: int
    done_minutes: int
    percent: int


class ScheduleGenerate(Schema):
    start: dt.date | None = None
    weeks: Annotated[int, Field(ge=1, le=104)] = 1
    # Minutos livres de segunda a domingo.
    minutes_per_day: Annotated[list[Annotated[int, Field(ge=0, le=1440)]], Field(min_length=7, max_length=7)]
    course_ids: Annotated[list[int], Field(max_length=200)] | None = None
    map_ids: Annotated[list[int], Field(max_length=200)] | None = None
    topic_minutes: Annotated[int, Field(ge=1, le=480)] = 30
    replace: bool = False

    @model_validator(mode="after")
    def _some_time(self):
        if sum(self.minutes_per_day) == 0:
            raise ValueError("Informe tempo livre em pelo menos um dia da semana.")
        return self


class ScheduleGenerated(Schema):
    created: int
    week_start: dt.date
    planned_minutes: int
    # Minutos que sobraram: não couberam nas semanas pedidas.
    left_over_minutes: int
    first_date: dt.date | None
    last_date: dt.date | None
