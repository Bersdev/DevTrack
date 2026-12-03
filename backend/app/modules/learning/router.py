from typing import Annotated

from fastapi import APIRouter, Query, status

from app.core.database import Db
from app.modules.auth.dependencies import CurrentUser
from app.modules.catalog.service import get_owned
from app.modules.learning import schemas, service
from app.modules.learning.models import LearningPath

router = APIRouter(tags=["Estudos e roadmaps"])
CREATED = status.HTTP_201_CREATED
NO_CONTENT = status.HTTP_204_NO_CONTENT


@router.get("/courses", response_model=list[schemas.CourseRead])
def list_courses(db: Db, user: CurrentUser):
    return service.list_courses(db, user.id)


@router.post("/courses", response_model=schemas.CourseRead, status_code=CREATED)
def create_course(data: schemas.CourseCreate, db: Db, user: CurrentUser):
    return service.create_course(db, user, data)


@router.patch("/courses/{course_id}", response_model=schemas.CourseRead)
def update_course(course_id: int, data: schemas.CourseUpdate, db: Db, user: CurrentUser):
    return service.update_course(db, user, course_id, data)


@router.delete("/courses/{course_id}", status_code=NO_CONTENT)
def delete_course(course_id: int, db: Db, user: CurrentUser):
    service.delete_course(db, user, course_id)


@router.post("/courses/import-playlist", response_model=schemas.CourseDetail, status_code=CREATED)
def import_playlist(data: schemas.PlaylistImport, db: Db, user: CurrentUser):
    return service.import_playlist(db, user, data)


@router.get("/courses/{course_id}", response_model=schemas.CourseDetail)
def read_course(course_id: int, db: Db, user: CurrentUser):
    return service.get_course(db, user, course_id)


@router.post("/courses/{course_id}/videos", response_model=schemas.VideoRead, status_code=CREATED)
def add_video(course_id: int, data: schemas.VideoCreate, db: Db, user: CurrentUser):
    return service.add_video(db, user, course_id, data)


@router.patch("/videos/{video_id}", response_model=schemas.VideoRead)
def update_video(video_id: int, data: schemas.VideoUpdate, db: Db, user: CurrentUser):
    return service.update_video(db, user, video_id, data)


@router.delete("/videos/{video_id}", status_code=NO_CONTENT)
def delete_video(video_id: int, db: Db, user: CurrentUser):
    service.delete_video(db, user, video_id)


@router.get("/library", response_model=list[schemas.LibraryGroup])
def library(db: Db, user: CurrentUser):
    return service.library(db, user)


@router.get("/library/performance", response_model=schemas.PerformanceRead)
def performance(db: Db, user: CurrentUser, days: Annotated[int, Query(ge=7, le=365)] = 30):
    return service.performance(db, user, days)


@router.get("/library/continue", response_model=schemas.ContinueRead | None)
def continue_watching(db: Db, user: CurrentUser):
    return service.continue_watching(db, user)


@router.post("/learning-paths/{path_id}/to-course", response_model=schemas.CourseDetail, status_code=CREATED)
def path_to_course(path_id: int, db: Db, user: CurrentUser):
    return service.path_to_course(db, user, path_id)


@router.get("/learning-paths", response_model=list[schemas.PathRead])
def list_paths(db: Db, user: CurrentUser):
    return service.list_paths(db, user.id)


@router.post("/learning-paths", response_model=schemas.PathRead, status_code=CREATED)
def create_path(data: schemas.PathCreate, db: Db, user: CurrentUser):
    return service.create_path(db, user, data)


@router.post("/learning-paths/import", response_model=schemas.PathDetail, status_code=CREATED)
def import_path(data: schemas.PathImport, db: Db, user: CurrentUser):
    return service.import_path(db, user, data)


@router.get("/learning-paths/{path_id}", response_model=schemas.PathDetail)
def read_path(path_id: int, db: Db, user: CurrentUser):
    return get_owned(db, LearningPath, path_id, user.id)


@router.patch("/learning-paths/{path_id}", response_model=schemas.PathRead)
def update_path(path_id: int, data: schemas.PathUpdate, db: Db, user: CurrentUser):
    return service.update_path(db, user, path_id, data)


@router.delete("/learning-paths/{path_id}", status_code=NO_CONTENT)
def delete_path(path_id: int, db: Db, user: CurrentUser):
    service.delete_path(db, user, path_id)


@router.post("/learning-paths/{path_id}/stages", response_model=schemas.StageRead, status_code=CREATED)
def create_stage(path_id: int, data: schemas.StageCreate, db: Db, user: CurrentUser):
    return service.create_stage(db, user, path_id, data.title)


@router.patch("/learning-stages/{stage_id}", response_model=schemas.StageRead)
def update_stage(stage_id: int, data: schemas.StageUpdate, db: Db, user: CurrentUser):
    return service.update_stage(db, user, stage_id, data)


@router.delete("/learning-stages/{stage_id}", status_code=NO_CONTENT)
def delete_stage(stage_id: int, db: Db, user: CurrentUser):
    service.delete_stage(db, user, stage_id)


@router.post("/learning-stages/{stage_id}/items", response_model=schemas.ItemRead, status_code=CREATED)
def create_item(stage_id: int, data: schemas.ItemCreate, db: Db, user: CurrentUser):
    return service.create_item(db, user, stage_id, data)


@router.patch("/learning-items/{item_id}", response_model=schemas.ItemRead)
def update_item(item_id: int, data: schemas.ItemUpdate, db: Db, user: CurrentUser):
    return service.update_item(db, user, item_id, data)


@router.delete("/learning-items/{item_id}", status_code=NO_CONTENT)
def delete_item(item_id: int, db: Db, user: CurrentUser):
    service.delete_item(db, user, item_id)


@router.get("/courses/{course_id}/weeks", response_model=list[schemas.WeekRead])
def list_weeks(course_id: int, db: Db, user: CurrentUser):
    return service.list_weeks(db, user, course_id)


@router.post("/courses/{course_id}/weeks", response_model=schemas.WeekRead, status_code=CREATED)
def create_week(course_id: int, data: schemas.WeekCreate, db: Db, user: CurrentUser):
    return service.create_week(db, user, course_id, data)


@router.patch("/weeks/{week_id}", response_model=schemas.WeekRead)
def update_week(week_id: int, data: schemas.WeekUpdate, db: Db, user: CurrentUser):
    return service.update_week(db, user, week_id, data)


@router.delete("/weeks/{week_id}", status_code=NO_CONTENT)
def delete_week(week_id: int, db: Db, user: CurrentUser):
    service.delete_week(db, user, week_id)
