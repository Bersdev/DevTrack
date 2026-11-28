from datetime import date, datetime

from sqlalchemy import Boolean, Date, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base, UTCDateTime, utcnow
from app.modules.learning.models import Video


class ScheduleItem(Base):
    """Algo planejado para um dia: um vídeo da Biblioteca ou uma atividade livre."""

    __tablename__ = "schedule_items"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    plan_date: Mapped[date] = mapped_column(Date, index=True)
    video_id: Mapped[int | None] = mapped_column(ForeignKey("course_videos.id", ondelete="CASCADE"))
    title: Mapped[str | None] = mapped_column(String(200))
    planned_minutes: Mapped[int] = mapped_column(Integer)
    done_at: Mapped[datetime | None] = mapped_column(UTCDateTime)
    map_id: Mapped[int | None] = mapped_column(ForeignKey("roadmap_maps.id", ondelete="CASCADE"))
    map_node_id: Mapped[str | None] = mapped_column(String(64))
    auto: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow)

    video: Mapped[Video | None] = relationship()

    @property
    def kind(self) -> str:
        return "video" if self.video_id else "map" if self.map_id else "free"

    @property
    def node_id(self) -> str | None:
        return self.map_node_id

    @property
    def display_title(self) -> str:
        return self.video.title if self.video else (self.title or "")

    @property
    def done(self) -> bool:
        # Um item de vídeo está feito quando o vídeo foi assistido, onde quer que isso tenha acontecido.
        if self.video:
            return self.video.completed_at is not None
        if self.map_id:
            # Preenchido pelo serviço a partir do progresso do mapa (outra tabela).
            return bool(getattr(self, "map_done", False))
        return self.done_at is not None

    @property
    def course_id(self) -> int | None:
        return self.video.course_id if self.video else None

    @property
    def thumbnail_url(self) -> str | None:
        return self.video.thumbnail_url if self.video else None
