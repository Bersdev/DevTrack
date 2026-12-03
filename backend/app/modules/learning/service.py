from datetime import timedelta
from zoneinfo import ZoneInfo

from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.core import rate_limit, youtube

from app.core.database import utcnow
from app.core.dates import local_today, reject_inverted_dates
from app.core.enums import CourseStatus
from app.core.errors import AppError, ValidationFailed
from app.modules.activity.service import record_activity
from app.modules.auth.models import User
from app.modules.catalog.models import Technology
from app.modules.catalog.service import get_or_create, get_owned
from app.modules.gamification import rules
from app.modules.gamification.service import evaluate_achievements, revoke_xp, sync_xp
from app.modules.learning import schemas
from app.modules.learning.csv_import import ParsedStage, parse_roadmap_csv
from app.modules.study_sessions.models import StudySession
from app.modules.learning.models import Course, CourseWeek, LearningPath, LearningPathItem, LearningPathStage, Video
from app.modules.notes.models import Note


def _sync_course_completion(db: Session, course: Course) -> None:
    if course.status == CourseStatus.COMPLETED and course.completed_at is None:
        course.completed_at = utcnow()
        sync_xp(db, course.user_id, rules.COURSE_COMPLETED, course.id, rules.XP_RULES[rules.COURSE_COMPLETED])
        record_activity(db, course.user_id, "course_completed", f"Curso concluído: {course.title}", "course", course.id)
    elif course.status != CourseStatus.COMPLETED and course.completed_at is not None:
        course.completed_at = None
        revoke_xp(db, course.user_id, rules.COURSE_COMPLETED, course.id)


def _apply_course(db: Session, course: Course, changes: dict) -> None:
    if changes.get("phase_id") is not None:
        from app.modules.planning.models import Phase  # importação local: evita ciclo entre módulos

        get_owned(db, Phase, changes["phase_id"], course.user_id)
    if "technology" in changes:
        name = changes.pop("technology")
        course.technology = get_or_create(db, Technology, course.user_id, name) if name else None
    for field, value in changes.items():
        setattr(course, field, value)


def create_course(db: Session, user: User, data: schemas.CourseCreate) -> Course:
    reject_inverted_dates(data.start_date, data.target_date)
    course = Course(user_id=user.id, title=data.title)
    db.add(course)
    _apply_course(db, course, data.model_dump())
    db.flush()
    _sync_course_completion(db, course)
    evaluate_achievements(db, user.id)
    db.commit()
    return course


def update_course(db: Session, user: User, course_id: int, data: schemas.CourseUpdate) -> Course:
    course = get_owned(db, Course, course_id, user.id)
    _apply_course(db, course, data.changes())
    reject_inverted_dates(course.start_date, course.target_date)
    _sync_course_completion(db, course)
    evaluate_achievements(db, user.id)
    db.commit()
    return course


def delete_course(db: Session, user: User, course_id: int) -> None:
    course = get_owned(db, Course, course_id, user.id)
    revoke_xp(db, user.id, rules.COURSE_COMPLETED, course.id)
    for video in course.videos:
        revoke_xp(db, user.id, rules.VIDEO_COMPLETED, video.id)
    db.delete(course)
    db.commit()


def _courses(user_id: int):
    return (
        select(Course)
        .where(Course.user_id == user_id)
        .options(selectinload(Course.videos), selectinload(Course.technology))
    )


def list_courses(db: Session, user_id: int) -> list[Course]:
    return list(db.scalars(_courses(user_id).order_by(Course.id.desc())))


# ---------- Biblioteca: vídeos do YouTube ----------

NO_TECHNOLOGY = "Outros"
YOUTUBE_CALLS_PER_HOUR = 30


class YouTubeNotConfigured(AppError):
    status_code = 503
    default_detail = (
        "A importação de playlists não está configurada. Defina a variável de ambiente YOUTUBE_API_KEY "
        "com uma chave da YouTube Data API v3. Vídeos avulsos continuam funcionando."
    )


class YouTubeFailed(AppError):
    status_code = 502


def _youtube_budget(db: Session, user: User) -> None:
    # A cota da chave é de quem hospeda o app: cada pessoa tem um limite por hora.
    rate_limit.hit(db, f"youtube:user:{user.id}", YOUTUBE_CALLS_PER_HOUR, 3600)


def _video_info(db: Session, user: User, ids: list[str]) -> dict[str, dict]:
    if not ids or not youtube.is_configured():
        return {}
    _youtube_budget(db, user)
    try:
        return youtube.fetch_videos(ids)
    except youtube.YouTubeError:
        return {}


def get_course(db: Session, user: User, course_id: int) -> Course:
    return get_owned(db, Course, course_id, user.id)


def add_video(db: Session, user: User, course_id: int, data: schemas.VideoCreate) -> Video:
    course = get_owned(db, Course, course_id, user.id)
    video_id, _ = youtube.parse_url(data.url)
    if not video_id:
        raise ValidationFailed("Informe o link de um vídeo do YouTube.")
    title, minutes = data.title, data.duration_minutes
    if title is None or minutes is None:
        info = _video_info(db, user, [video_id]).get(video_id)
        if info:
            title = title or info["title"]
            minutes = info["duration_minutes"] if minutes is None else minutes
    title = title or youtube.oembed_title(video_id)
    if not title:
        raise ValidationFailed("Não foi possível obter o título do vídeo. Informe o título.")
    position = max((video.position for video in course.videos), default=-1) + 1
    video = Video(user_id=user.id, youtube_id=video_id, title=title, duration_minutes=minutes or 0, position=position)
    course.videos.append(video)
    db.commit()
    db.refresh(video)
    return video


def update_video(db: Session, user: User, video_id: int, data: schemas.VideoUpdate) -> Video:
    video = get_owned(db, Video, video_id, user.id)
    changes = data.changes()
    completed = changes.pop("completed", None)
    if "last_position_seconds" in changes:
        video.last_watched_at = utcnow()
    for field, value in changes.items():
        setattr(video, field, value)
    if completed is True and video.completed_at is None:
        video.completed_at = utcnow()
        video.last_watched_at = video.completed_at
        sync_xp(db, user.id, rules.VIDEO_COMPLETED, video.id, rules.XP_RULES[rules.VIDEO_COMPLETED])
        record_activity(db, user.id, "video_completed", f"Vídeo assistido: {video.title}", "video", video.id)
    elif completed is False and video.completed_at is not None:
        video.completed_at = None
        revoke_xp(db, user.id, rules.VIDEO_COMPLETED, video.id)
    evaluate_achievements(db, user.id)
    db.commit()
    db.refresh(video)
    return video


def delete_video(db: Session, user: User, video_id: int) -> None:
    video = get_owned(db, Video, video_id, user.id)
    revoke_xp(db, user.id, rules.VIDEO_COMPLETED, video.id)
    db.delete(video)
    db.commit()


def library(db: Session, user: User) -> list[dict]:
    """Cursos agrupados por tecnologia, com o progresso calculado dos vídeos assistidos."""
    groups: dict[str, dict] = {}
    for course in db.scalars(_courses(user.id)):
        name = course.technology_name or NO_TECHNOLOGY
        group = groups.setdefault(
            name,
            {"technology": name, "courses": 0, "total_videos": 0, "completed_videos": 0, "total_minutes": 0, "completed_minutes": 0},
        )
        group["courses"] += 1
        group["total_videos"] += course.total_videos
        group["completed_videos"] += course.completed_videos
        group["total_minutes"] += course.total_minutes
        group["completed_minutes"] += course.completed_minutes
    for group in groups.values():
        total = group["total_videos"]
        group["progress_percent"] = round(group["completed_videos"] * 100 / total) if total else 0
    return sorted(groups.values(), key=lambda group: (group["technology"] == NO_TECHNOLOGY, group["technology"].casefold()))


def performance(db: Session, user: User, days: int) -> dict:
    """Vídeos assistidos nos últimos `days` dias, por tecnologia e por dia, comparados ao período anterior."""
    zone = ZoneInfo(user.timezone)
    today = local_today(user.timezone)
    start = today - timedelta(days=days - 1)
    previous_start = start - timedelta(days=days)
    watched = db.scalars(
        select(Video)
        .where(Video.user_id == user.id, Video.completed_at.is_not(None))
        .options(selectinload(Video.course).selectinload(Course.technology))
    ).all()
    daily = {start + timedelta(days=offset): {"videos": 0, "minutes": 0} for offset in range(days)}
    by_technology: dict[str, dict] = {}
    previous = {"videos": 0, "minutes": 0}
    for video in watched:
        day = video.completed_at.astimezone(zone).date()
        if start <= day <= today:
            daily[day]["videos"] += 1
            daily[day]["minutes"] += video.duration_minutes
            group = by_technology.setdefault(video.course.technology_name or NO_TECHNOLOGY, {"videos": 0, "minutes": 0})
            group["videos"] += 1
            group["minutes"] += video.duration_minutes
        elif previous_start <= day < start:
            previous["videos"] += 1
            previous["minutes"] += video.duration_minutes
    study_minutes = db.scalar(
        select(func.coalesce(func.sum(StudySession.duration_minutes), 0)).where(
            StudySession.user_id == user.id, StudySession.study_date >= start, StudySession.study_date <= today
        )
    )
    return {
        "days": days,
        "videos": sum(day["videos"] for day in daily.values()),
        "minutes": sum(day["minutes"] for day in daily.values()),
        "study_minutes": study_minutes,
        "previous": previous,
        "by_technology": sorted(
            ({"technology": name, **values} for name, values in by_technology.items()),
            key=lambda group: (-group["minutes"], group["technology"].casefold()),
        ),
        "daily": [{"date": day, **values} for day, values in daily.items()],
    }


def continue_watching(db: Session, user: User) -> dict | None:
    """O último vídeo aberto; se ele já foi concluído, o próximo pendente do mesmo curso."""
    last = db.scalar(
        select(Video)
        .where(Video.user_id == user.id, Video.last_watched_at.is_not(None))
        .order_by(Video.last_watched_at.desc())
        .limit(1)
    )
    if last is None:
        return None
    if last.completed_at is None:
        return {"course": last.course, "video": last}
    videos = last.course.videos
    index = videos.index(last)
    pending = next((video for video in videos[index + 1 :] + videos[:index] if video.completed_at is None), None)
    return {"course": last.course, "video": pending} if pending else None


def import_playlist(db: Session, user: User, data: schemas.PlaylistImport) -> Course:
    _, playlist_id = youtube.parse_url(data.url)
    if not playlist_id:
        raise ValidationFailed("Informe o link de uma playlist do YouTube (com list= no endereço).")
    if not youtube.is_configured():
        raise YouTubeNotConfigured()
    _youtube_budget(db, user)
    try:
        playlist_title, ids = youtube.fetch_playlist(playlist_id)
        info = youtube.fetch_videos(ids)
    except youtube.YouTubeError as error:
        raise YouTubeFailed(str(error)) from error
    # Vídeos privados ou removidos não voltam da API: ficam de fora.
    available = [video_id for video_id in ids if video_id in info]
    if not available:
        raise ValidationFailed("A playlist não tem vídeos públicos para importar.")
    course = Course(
        user_id=user.id,
        title=data.title or playlist_title,
        provider="YouTube",
        url=f"https://www.youtube.com/playlist?list={playlist_id}",
        youtube_playlist_id=playlist_id,
    )
    db.add(course)
    _apply_course(db, course, {"technology": data.technology})
    for position, video_id in enumerate(available):
        meta = info[video_id]
        course.videos.append(
            Video(user_id=user.id, youtube_id=video_id, title=meta["title"], duration_minutes=meta["duration_minutes"], position=position)
        )
    db.flush()
    record_activity(db, user.id, "course_imported", f"Playlist importada: {course.title}", "course", course.id)
    db.commit()
    db.refresh(course)
    return course


def path_to_course(db: Session, user: User, path_id: int) -> Course:
    """Cria um curso com os conteúdos do roadmap que são vídeos do YouTube. O roadmap continua."""
    path = get_owned(db, LearningPath, path_id, user.id)
    found = []
    for stage in path.stages:
        for item in stage.items:
            video_id = youtube.parse_url(item.url)[0] if item.url else None
            if video_id:
                found.append((item, video_id))
    if not found:
        raise ValidationFailed("Este roadmap não tem conteúdos com link de vídeo do YouTube.")
    info = _video_info(db, user, [video_id for _, video_id in found])
    course = Course(user_id=user.id, title=path.title, description=path.description, technology=path.technology)
    db.add(course)
    for position, (item, video_id) in enumerate(found):
        course.videos.append(
            Video(
                user_id=user.id,
                youtube_id=video_id,
                title=item.title,
                duration_minutes=info.get(video_id, {}).get("duration_minutes", 0),
                position=position,
                completed_at=item.completed_at,
            )
        )
    db.flush()
    record_activity(db, user.id, "course_from_roadmap", f"Roadmap virou curso: {course.title}", "course", course.id)
    db.commit()
    db.refresh(course)
    return course


def _apply_path(db: Session, path: LearningPath, changes: dict) -> None:
    if "technology" in changes:
        name = changes.pop("technology")
        path.technology = get_or_create(db, Technology, path.user_id, name) if name else None
    for field, value in changes.items():
        setattr(path, field, value)
    reject_inverted_dates(path.start_date, path.target_date)


def create_path(db: Session, user: User, data: schemas.PathCreate) -> LearningPath:
    path = LearningPath(user_id=user.id, title=data.title)
    db.add(path)
    _apply_path(db, path, data.model_dump())
    db.commit()
    return path


def import_path(db: Session, user: User, data: schemas.PathImport) -> LearningPath:
    """Cria a trilha inteira de uma vez: ou tudo é salvo, ou nada (um único commit)."""
    path = add_path(db, user, data.title, data.technology, None, parse_roadmap_csv(data.content))
    record_activity(db, user.id, "learning_path_imported", f"Roadmap importado: {path.title}", "learning", path.id)
    db.commit()
    db.refresh(path)
    return path


def add_path(
    db: Session,
    user: User,
    title: str,
    technology: str | None,
    description: str | None,
    stages: list[ParsedStage],
) -> LearningPath:
    """Monta trilha, etapas e conteúdos sem commit, para quem chama decidir quando salvar."""
    path = LearningPath(user_id=user.id, title=title)
    db.add(path)
    _apply_path(db, path, {"technology": technology, "description": description})
    for stage_position, parsed in enumerate(stages):
        stage = LearningPathStage(user_id=user.id, title=parsed.title, position=stage_position)
        path.stages.append(stage)
        for item_position, item in enumerate(parsed.items):
            stage.items.append(
                LearningPathItem(
                    user_id=user.id, title=item.title, url=item.url, notes=item.notes, position=item_position
                )
            )
    db.flush()
    return path


def update_path(db: Session, user: User, path_id: int, data: schemas.PathUpdate) -> LearningPath:
    path = get_owned(db, LearningPath, path_id, user.id)
    _apply_path(db, path, data.changes())
    db.commit()
    return path


def _revoke_items_xp(db: Session, user_id: int, items: list[LearningPathItem]) -> None:
    for item in items:
        revoke_xp(db, user_id, rules.ITEM_COMPLETED, item.id)


def delete_path(db: Session, user: User, path_id: int) -> None:
    path = get_owned(db, LearningPath, path_id, user.id)
    _revoke_items_xp(db, user.id, [item for stage in path.stages for item in stage.items])
    db.delete(path)
    db.commit()


def list_paths(db: Session, user_id: int) -> list[LearningPath]:
    return list(db.scalars(select(LearningPath).where(LearningPath.user_id == user_id).order_by(LearningPath.id.desc())))


def create_stage(db: Session, user: User, path_id: int, title: str) -> LearningPathStage:
    path = get_owned(db, LearningPath, path_id, user.id)
    stage = LearningPathStage(user_id=user.id, path_id=path.id, title=title, position=len(path.stages))
    db.add(stage)
    db.commit()
    return stage


def update_stage(db: Session, user: User, stage_id: int, data: schemas.StageUpdate) -> LearningPathStage:
    stage = get_owned(db, LearningPathStage, stage_id, user.id)
    for field, value in data.changes().items():
        setattr(stage, field, value)
    db.commit()
    return stage


def delete_stage(db: Session, user: User, stage_id: int) -> None:
    stage = get_owned(db, LearningPathStage, stage_id, user.id)
    _revoke_items_xp(db, user.id, stage.items)
    db.delete(stage)
    db.commit()


def create_item(db: Session, user: User, stage_id: int, data: schemas.ItemCreate) -> LearningPathItem:
    stage = get_owned(db, LearningPathStage, stage_id, user.id)
    if data.course_id is not None:
        get_owned(db, Course, data.course_id, user.id)
    item = LearningPathItem(user_id=user.id, stage_id=stage.id, position=len(stage.items), **data.model_dump())
    db.add(item)
    db.commit()
    return item


def update_item(db: Session, user: User, item_id: int, data: schemas.ItemUpdate) -> LearningPathItem:
    item = get_owned(db, LearningPathItem, item_id, user.id)
    changes = data.changes()
    if changes.get("course_id") is not None:
        get_owned(db, Course, changes["course_id"], user.id)
    completed = changes.pop("completed", None)
    for field, value in changes.items():
        setattr(item, field, value)
    if completed is True and item.completed_at is None:
        item.completed_at = utcnow()
        sync_xp(db, user.id, rules.ITEM_COMPLETED, item.id, rules.XP_RULES[rules.ITEM_COMPLETED])
        record_activity(db, user.id, "learning_item_completed", f"Conteúdo concluído: {item.title}", "learning", item.id)
    elif completed is False and item.completed_at is not None:
        item.completed_at = None
        revoke_xp(db, user.id, rules.ITEM_COMPLETED, item.id)
    evaluate_achievements(db, user.id)
    db.commit()
    db.refresh(item)
    return item


def delete_item(db: Session, user: User, item_id: int) -> None:
    item = get_owned(db, LearningPathItem, item_id, user.id)
    revoke_xp(db, user.id, rules.ITEM_COMPLETED, item.id)
    db.delete(item)
    db.commit()


# ---------- Semanas de um curso ----------


def list_weeks(db: Session, user: User, course_id: int) -> list[CourseWeek]:
    get_owned(db, Course, course_id, user.id)
    query = select(CourseWeek).where(CourseWeek.user_id == user.id, CourseWeek.course_id == course_id)
    return list(db.scalars(query.order_by(CourseWeek.position, CourseWeek.id)))


def create_week(db: Session, user: User, course_id: int, data: schemas.WeekCreate) -> CourseWeek:
    get_owned(db, Course, course_id, user.id)
    if data.note_id is not None:
        get_owned(db, Note, data.note_id, user.id)
    position = db.scalar(
        select(func.coalesce(func.max(CourseWeek.position) + 1, 0)).where(CourseWeek.user_id == user.id, CourseWeek.course_id == course_id)
    )
    week = CourseWeek(user_id=user.id, course_id=course_id, position=position, **data.model_dump())
    db.add(week)
    db.commit()
    return week


def update_week(db: Session, user: User, week_id: int, data: schemas.WeekUpdate) -> CourseWeek:
    week = get_owned(db, CourseWeek, week_id, user.id)
    changes = data.changes()
    if changes.get("note_id") is not None:
        get_owned(db, Note, changes["note_id"], user.id)
    for field, value in changes.items():
        setattr(week, field, value)
    # Marcar algo numa semana não iniciada a coloca em andamento. Concluir é sempre decisão da pessoa.
    if week.status == "pending" and "status" not in changes and (week.lecture_done or week.pset_done or week.reviewed):
        week.status = "in_progress"
    db.commit()
    return week


def delete_week(db: Session, user: User, week_id: int) -> None:
    db.delete(get_owned(db, CourseWeek, week_id, user.id))
    db.commit()
