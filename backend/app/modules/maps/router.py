from fastapi import APIRouter, status

from app.core.database import Db
from app.modules.auth.dependencies import CurrentUser
from app.modules.maps import schemas, service

router = APIRouter(tags=["Mapas (estilo roadmap.sh)"])


@router.get("/maps", response_model=list[schemas.MapRead])
def list_maps(db: Db, user: CurrentUser):
    return service.list_maps(db, user)


@router.post("/maps/import", response_model=schemas.MapDetail, status_code=status.HTTP_201_CREATED)
def import_map(data: schemas.MapImport, db: Db, user: CurrentUser):
    return service.detail(db, user, service.import_map(db, user, data).id)


@router.post("/learning-paths/{path_id}/to-map", response_model=schemas.MapDetail, status_code=status.HTTP_201_CREATED)
def path_to_map(path_id: int, db: Db, user: CurrentUser):
    return service.detail(db, user, service.from_path(db, user, path_id).id)


@router.get("/maps/{map_id}", response_model=schemas.MapDetail)
def read_map(map_id: int, db: Db, user: CurrentUser):
    return service.detail(db, user, map_id)


@router.patch("/maps/{map_id}", response_model=schemas.MapRead)
def rename_map(map_id: int, data: schemas.MapUpdate, db: Db, user: CurrentUser):
    return service.rename(db, user, map_id, data.title)


@router.delete("/maps/{map_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_map(map_id: int, db: Db, user: CurrentUser):
    service.delete(db, user, map_id)


@router.put("/maps/{map_id}/nodes/{node_id}", response_model=schemas.NodeState)
def update_node(map_id: int, node_id: str, data: schemas.NodeUpdate, db: Db, user: CurrentUser):
    return service.update_node(db, user, map_id, node_id, data)
