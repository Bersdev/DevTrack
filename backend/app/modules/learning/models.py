from datetime import date, datetime

from sqlalchemy import Boolean, Date, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base, UTCDateTime, utcnow
from app.core.enums import CourseRole, CourseStatus, enum_column
from app.modules.catalog.models import Technology


class Course(Base):
    __tablename__ = "courses"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    title: Mapped[str] = mapped_column(String(200))
    provider: Mapped[str | None] = mapped_column(String(100))
    url: Mapped[str | None] = mapped_column(String(500))
    status: Mapped[CourseStatus] = mapped_column(enum_column(CourseStatus), default=CourseStatus.PLANNED)
    start_date: Mapped[date | None] = mapped_column(Date)
    target_date: Mapped[date | None] = mapped_column(Date)
    completed_at: Mapped[datetime | None] = mapped_column(UTCDateTime)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow)
    # Biblioteca: o curso agrupa vídeos de referência de uma tecnologia (como um "assunto").
    description: Mapped[str | None] = mapped_column(Text)
    technology_id: Mapped[int | None] = mapped_column(ForeignKey("technologies.id", ondelete="SET NULL"))
    youtube_playlist_id: Mapped[str | None] = mapped_column(String(64))
    # Plano de estudos: papel do curso, custo, idioma, carga horária e por que assistir.
    role: Mapped[CourseRole | None] = mapped_column(enum_column(CourseRole))
    cost: Mapped[str | None] = mapped_column(String(100))
    language: Mapped[str | None] = mapped_column(String(100))
    hours: Mapped[int | None] = mapped_column(Integer)
    why_watch: Mapped[str | None] = mapped_column(Text)
    # Sem ON DELETE: planning.service.delete_phase desliga cursos e projetos antes de apagar a fase.
    phase_id: Mapped[int | None] = mapped_column(ForeignKey("phases.id"))

    technology: Mapped[Technology | None] = relationship()
    videos: Mapped[list["Video"]] = relationship(
        back_populates="course", cascade="all, delete-orphan", order_by="[Video.position, Video.id]"
    )

    @property
    def technology_name(self) -> str | None:
        return self.technology.name if self.technology else None

    @property
    def total_videos(self) -> int:
        return len(self.videos)

    @property
    def completed_videos(self) -> int:
        return sum(1 for video in self.videos if video.completed_at)

    @property
    def total_minutes(self) -> int:
        return sum(video.duration_minutes for video in self.videos)

    @property
    def completed_minutes(self) -> int:
        return sum(video.duration_minutes for video in self.videos if video.completed_at)

    @property
    def progress_percent(self) -> int:
        return round(self.completed_videos * 100 / self.total_videos) if self.videos else 0

    @property
    def thumbnail_url(self) -> str | None:
        return self.videos[0].thumbnail_url if self.videos else None


class Video(Base):
    """Vídeo do YouTube de um curso. Guarda só o ID validado; o player é montado no front."""

    __tablename__ = "course_videos"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    course_id: Mapped[int] = mapped_column(ForeignKey("courses.id", ondelete="CASCADE"), index=True)
    youtube_id: Mapped[str] = mapped_column(String(11))
    title: Mapped[str] = mapped_column(String(200))
    duration_minutes: Mapped[int] = mapped_column(Integer, default=0)
    position: Mapped[int] = mapped_column(Integer, default=0)
    completed_at: Mapped[datetime | None] = mapped_column(UTCDateTime)
    last_position_seconds: Mapped[int] = mapped_column(Integer, default=0)
    last_watched_at: Mapped[datetime | None] = mapped_column(UTCDateTime, index=True)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow)

    course: Mapped[Course] = relationship(back_populates="videos")

    @property
    def thumbnail_url(self) -> str:
        return f"https://i.ytimg.com/vi/{self.youtube_id}/hqdefault.jpg"


class LearningPath(Base):
    __tablename__ = "learning_paths"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    title: Mapped[str] = mapped_column(String(200))
    description: Mapped[str | None] = mapped_column(Text)
    technology_id: Mapped[int | None] = mapped_column(ForeignKey("technologies.id", ondelete="SET NULL"))
    start_date: Mapped[date | None] = mapped_column(Date)
    target_date: Mapped[date | None] = mapped_column(Date)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow)

    technology: Mapped[Technology | None] = relationship()
    stages: Mapped[list["LearningPathStage"]] = relationship(
        back_populates="path", cascade="all, delete-orphan", order_by="LearningPathStage.position"
    )

    @property
    def technology_name(self) -> str | None:
        return self.technology.name if self.technology else None

    @property
    def total_items(self) -> int:
        return sum(len(stage.items) for stage in self.stages)

    @property
    def completed_items(self) -> int:
        return sum(1 for stage in self.stages for item in stage.items if item.completed_at)

    @property
    def progress_percent(self) -> int:
        return round(self.completed_items * 100 / self.total_items) if self.total_items else 0


class LearningPathStage(Base):
    __tablename__ = "learning_path_stages"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    path_id: Mapped[int] = mapped_column(ForeignKey("learning_paths.id", ondelete="CASCADE"), index=True)
    title: Mapped[str] = mapped_column(String(200))
    position: Mapped[int] = mapped_column(Integer, default=0)

    path: Mapped[LearningPath] = relationship(back_populates="stages")
    items: Mapped[list["LearningPathItem"]] = relationship(
        back_populates="stage", cascade="all, delete-orphan", order_by="LearningPathItem.position"
    )


class LearningPathItem(Base):
    __tablename__ = "learning_path_items"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    stage_id: Mapped[int] = mapped_column(ForeignKey("learning_path_stages.id", ondelete="CASCADE"), index=True)
    title: Mapped[str] = mapped_column(String(200))
    url: Mapped[str | None] = mapped_column(String(500))
    notes: Mapped[str | None] = mapped_column(Text)
    course_id: Mapped[int | None] = mapped_column(ForeignKey("courses.id", ondelete="SET NULL"))
    position: Mapped[int] = mapped_column(Integer, default=0)
    completed_at: Mapped[datetime | None] = mapped_column(UTCDateTime)

    stage: Mapped[LearningPathStage] = relationship(back_populates="items")
    course: Mapped[Course | None] = relationship()

    @property
    def course_title(self) -> str | None:
        return self.course.title if self.course else None


class CourseWeek(Base):
    """Semana (ou módulo) de um curso, como no CS50: aula, exercício e revisão marcados à parte."""

    __tablename__ = "course_weeks"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    course_id: Mapped[int] = mapped_column(ForeignKey("courses.id", ondelete="CASCADE"), index=True)
    label: Mapped[str] = mapped_column(String(200))
    position: Mapped[int] = mapped_column(Integer, default=0)
    study_date: Mapped[date | None] = mapped_column(Date)
    status: Mapped[str] = mapped_column(String(12), default="pending")
    lecture_done: Mapped[bool] = mapped_column(Boolean, default=False)
    pset_done: Mapped[bool] = mapped_column(Boolean, default=False)
    reviewed: Mapped[bool] = mapped_column(Boolean, default=False)
    note_id: Mapped[int | None] = mapped_column(ForeignKey("notes.id", ondelete="SET NULL"))
    source_key: Mapped[str | None] = mapped_column(String(80))
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow)
