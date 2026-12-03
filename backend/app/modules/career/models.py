from datetime import date, datetime
from enum import StrEnum

from sqlalchemy import Date, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base, UTCDateTime, utcnow
from app.core.enums import enum_column


class PostKind(StrEnum):
    PROJECT = "project"
    SHORT = "short"


class PostStatus(StrEnum):
    PLANNED = "planned"
    DRAFT = "draft"
    PUBLISHED = "published"


class JobPriority(StrEnum):
    FIRST = "first"  # tentar primeiro
    ALSO = "also"  # tentar também
    LATER = "later"  # mais para frente
    WATCH = "watch"  # acompanhar


class JobStatus(StrEnum):
    NOT_APPLIED = "not_applied"
    APPLIED = "applied"
    INTERVIEW = "interview"
    OFFER = "offer"
    REJECTED = "rejected"


class Post(Base):
    """Post do LinkedIn planejado, em rascunho ou publicado."""

    __tablename__ = "posts"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    title: Mapped[str] = mapped_column(String(200))
    kind: Mapped[PostKind] = mapped_column(enum_column(PostKind))
    status: Mapped[PostStatus] = mapped_column(enum_column(PostStatus), default=PostStatus.PLANNED)
    planned_date: Mapped[date | None] = mapped_column(Date)
    url: Mapped[str | None] = mapped_column(String(500))
    body: Mapped[str | None] = mapped_column(Text)
    project_id: Mapped[int | None] = mapped_column(ForeignKey("projects.id", ondelete="SET NULL"))
    phase_id: Mapped[int | None] = mapped_column(ForeignKey("phases.id", ondelete="SET NULL"))
    archived_at: Mapped[datetime | None] = mapped_column(UTCDateTime)
    source_key: Mapped[str | None] = mapped_column(String(80))
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow)

    @property
    def archived(self) -> bool:
        return self.archived_at is not None


class Job(Base):
    """Vaga-alvo: empresa, cargo, prioridade e em que pé está a candidatura."""

    __tablename__ = "jobs"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    company: Mapped[str] = mapped_column(String(200))
    role: Mapped[str] = mapped_column(String(200))
    priority: Mapped[JobPriority] = mapped_column(enum_column(JobPriority), default=JobPriority.ALSO)
    url: Mapped[str | None] = mapped_column(String(500))
    min_semester: Mapped[int | None] = mapped_column(Integer)
    status: Mapped[JobStatus] = mapped_column(enum_column(JobStatus), default=JobStatus.NOT_APPLIED)
    status_date: Mapped[date | None] = mapped_column(Date)
    notes: Mapped[str | None] = mapped_column(Text)
    archived_at: Mapped[datetime | None] = mapped_column(UTCDateTime)
    source_key: Mapped[str | None] = mapped_column(String(80))
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow)

    @property
    def archived(self) -> bool:
        return self.archived_at is not None
