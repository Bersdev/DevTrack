from datetime import date

from fastapi import APIRouter, status

from app.core.database import Db
from app.core.dates import local_today
from app.modules.auth.dependencies import CurrentUser
from app.modules.schedule import schemas, service

router = APIRouter(prefix="/schedule", tags=["Cronograma"])


@router.get("", response_model=schemas.ScheduleWeek)
def read_week(db: Db, user: CurrentUser, week_start: date | None = None):
    return service.week(db, user, week_start or local_today(user.timezone))


@router.post("", response_model=schemas.ScheduleRead, status_code=status.HTTP_201_CREATED)
def add_item(data: schemas.ScheduleCreate, db: Db, user: CurrentUser):
    return service.add(db, user, data)


@router.post("/generate", response_model=schemas.ScheduleGenerated, status_code=status.HTTP_201_CREATED)
def generate(data: schemas.ScheduleGenerate, db: Db, user: CurrentUser):
    return service.generate(db, user, data)


@router.patch("/{item_id}", response_model=schemas.ScheduleRead)
def update_item(item_id: int, data: schemas.ScheduleUpdate, db: Db, user: CurrentUser):
    return service.update(db, user, item_id, data)


@router.delete("/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_item(item_id: int, db: Db, user: CurrentUser):
    service.remove(db, user, item_id)
