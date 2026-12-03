from datetime import date

from fastapi import APIRouter, status

from app.core.database import Db
from app.core.dates import local_today
from app.modules.auth.dependencies import CurrentUser
from app.modules.planning import overview, schemas, service
from app.modules.schedule.service import monday_of

router = APIRouter(prefix="/planning", tags=["Plano"])
CREATED = status.HTTP_201_CREATED
NO_CONTENT = status.HTTP_204_NO_CONTENT


@router.get("/phases", response_model=list[schemas.PhaseRead])
def list_phases(db: Db, user: CurrentUser):
    return service.list_phases(db, user)


@router.post("/phases", response_model=schemas.PhaseRead, status_code=CREATED)
def create_phase(data: schemas.PhaseCreate, db: Db, user: CurrentUser):
    return service.create_phase(db, user, data)


@router.patch("/phases/{phase_id}", response_model=schemas.PhaseRead)
def update_phase(phase_id: int, data: schemas.PhaseUpdate, db: Db, user: CurrentUser):
    return service.update_phase(db, user, phase_id, data)


@router.delete("/phases/{phase_id}", status_code=NO_CONTENT)
def delete_phase(phase_id: int, db: Db, user: CurrentUser):
    service.delete_phase(db, user, phase_id)


@router.get("/pipeline", response_model=list[schemas.PipelineRead])
def list_items(db: Db, user: CurrentUser, archived: bool = False):
    return service.list_items(db, user, archived)


@router.post("/pipeline", response_model=schemas.PipelineRead, status_code=CREATED)
def create_item(data: schemas.PipelineCreate, db: Db, user: CurrentUser):
    return service.create_item(db, user, data)


@router.patch("/pipeline/{item_id}", response_model=schemas.PipelineRead)
def update_item(item_id: int, data: schemas.PipelineUpdate, db: Db, user: CurrentUser):
    return service.update_item(db, user, item_id, data)


@router.delete("/pipeline/{item_id}", status_code=NO_CONTENT)
def delete_item(item_id: int, db: Db, user: CurrentUser):
    service.delete_item(db, user, item_id)


@router.get("/hour-targets", response_model=list[schemas.HourTargetRead])
def list_targets(db: Db, user: CurrentUser):
    return service.list_targets(db, user)


@router.post("/hour-targets", response_model=schemas.HourTargetRead, status_code=CREATED)
def create_target(data: schemas.HourTargetCreate, db: Db, user: CurrentUser):
    return service.create_target(db, user, data)


@router.patch("/hour-targets/{target_id}", response_model=schemas.HourTargetRead)
def update_target(target_id: int, data: schemas.HourTargetUpdate, db: Db, user: CurrentUser):
    return service.update_target(db, user, target_id, data)


@router.delete("/hour-targets/{target_id}", status_code=NO_CONTENT)
def delete_target(target_id: int, db: Db, user: CurrentUser):
    service.delete_target(db, user, target_id)


@router.get("/hours", response_model=schemas.HoursWeek)
def hours_week(db: Db, user: CurrentUser, week_start: date | None = None):
    return service.hours_week(db, user, week_start or monday_of(local_today(user.timezone)))


@router.get("/overview", response_model=schemas.Overview)
def read_overview(db: Db, user: CurrentUser):
    return overview.overview(db, user)


@router.get("/calendar", response_model=list[schemas.CalendarEvent])
def read_calendar(start: date, end: date, db: Db, user: CurrentUser):
    return overview.calendar(db, user, start, end)
