from datetime import date, datetime
from enum import StrEnum

from sqlalchemy import Date, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base, UTCDateTime, utcnow
from app.core.enums import enum_column


class PhaseStatus(StrEnum):
    NOT_STARTED = "not_started"
    IN_PROGRESS = "in_progress"
    DONE = "done"


class Pipeline(StrEnum):
    TECHNOLOGY = "technology"
    BOOK = "book"
    ACADEMIC = "academic"
    FREE_STUDY = "free_study"
    PROJECT = "project"


class PipelineStatus(StrEnum):
    PLANNED = "planned"
    ACTIVE = "active"
    DONE = "done"


class Phase(Base):
    """Uma fase do plano: período, objetivo, entrega e o critério de "pronto"."""

    __tablename__ = "phases"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    number: Mapped[str] = mapped_column(String(10))
    name: Mapped[str] = mapped_column(String(200))
    start_date: Mapped[date | None] = mapped_column(Date)
    end_date: Mapped[date | None] = mapped_column(Date)
    objective: Mapped[str | None] = mapped_column(Text)
    deliverable: Mapped[str | None] = mapped_column(Text)
    done_when: Mapped[str | None] = mapped_column(Text)
    status: Mapped[PhaseStatus] = mapped_column(enum_column(PhaseStatus), default=PhaseStatus.NOT_STARTED)
    position: Mapped[int] = mapped_column(Integer, default=0)
    source_key: Mapped[str | None] = mapped_column(String(80))
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow)

    @property
    def duration_days(self) -> int | None:
        """Calculada do período, para nunca discordar das datas."""
        if self.start_date and self.end_date:
            return (self.end_date - self.start_date).days + 1
        return None


class PipelineItem(Base):
    """Um item de um dos cinco pipelines (tecnologia, livro...). Só um fica ativo por pipeline."""

    __tablename__ = "pipeline_items"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    pipeline: Mapped[Pipeline] = mapped_column(enum_column(Pipeline))
    title: Mapped[str] = mapped_column(String(200))
    status: Mapped[PipelineStatus] = mapped_column(enum_column(PipelineStatus), default=PipelineStatus.PLANNED)
    start_date: Mapped[date | None] = mapped_column(Date)
    end_date: Mapped[date | None] = mapped_column(Date)
    deliverable: Mapped[str | None] = mapped_column(Text)
    notes: Mapped[str | None] = mapped_column(Text)
    phase_id: Mapped[int | None] = mapped_column(ForeignKey("phases.id", ondelete="SET NULL"))
    position: Mapped[int] = mapped_column(Integer, default=0)
    archived_at: Mapped[datetime | None] = mapped_column(UTCDateTime)
    source_key: Mapped[str | None] = mapped_column(String(80))
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow)

    @property
    def archived(self) -> bool:
        return self.archived_at is not None


class HourTarget(Base):
    """Meta semanal de minutos de uma atividade, válida num intervalo de datas (etapas do plano)."""

    __tablename__ = "hour_targets"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    activity: Mapped[str] = mapped_column(String(60))
    weekly_minutes: Mapped[int] = mapped_column(Integer)
    start_date: Mapped[date | None] = mapped_column(Date)
    end_date: Mapped[date | None] = mapped_column(Date)
    position: Mapped[int] = mapped_column(Integer, default=0)
    source_key: Mapped[str | None] = mapped_column(String(80))
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow)
