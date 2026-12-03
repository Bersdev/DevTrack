from fastapi import APIRouter, status

from app.core.database import Db
from app.modules.auth.dependencies import CurrentUser
from app.modules.career import schemas, service

router = APIRouter(tags=["Posts e vagas"])
CREATED = status.HTTP_201_CREATED
NO_CONTENT = status.HTTP_204_NO_CONTENT


@router.get("/posts", response_model=list[schemas.PostRead])
def list_posts(db: Db, user: CurrentUser, archived: bool = False):
    return service.list_posts(db, user, archived)


@router.post("/posts", response_model=schemas.PostRead, status_code=CREATED)
def create_post(data: schemas.PostCreate, db: Db, user: CurrentUser):
    return service.create_post(db, user, data)


@router.patch("/posts/{post_id}", response_model=schemas.PostRead)
def update_post(post_id: int, data: schemas.PostUpdate, db: Db, user: CurrentUser):
    return service.update_post(db, user, post_id, data)


@router.delete("/posts/{post_id}", status_code=NO_CONTENT)
def delete_post(post_id: int, db: Db, user: CurrentUser):
    service.delete_post(db, user, post_id)


@router.get("/jobs", response_model=list[schemas.JobRead])
def list_jobs(db: Db, user: CurrentUser, archived: bool = False):
    return service.list_jobs(db, user, archived)


@router.post("/jobs", response_model=schemas.JobRead, status_code=CREATED)
def create_job(data: schemas.JobCreate, db: Db, user: CurrentUser):
    return service.create_job(db, user, data)


@router.patch("/jobs/{job_id}", response_model=schemas.JobRead)
def update_job(job_id: int, data: schemas.JobUpdate, db: Db, user: CurrentUser):
    return service.update_job(db, user, job_id, data)


@router.delete("/jobs/{job_id}", status_code=NO_CONTENT)
def delete_job(job_id: int, db: Db, user: CurrentUser):
    service.delete_job(db, user, job_id)
