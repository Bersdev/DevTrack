from datetime import date

from fastapi import APIRouter
from fastapi.encoders import jsonable_encoder
from fastapi.responses import JSONResponse

from app.core.database import Db
from app.modules.auth.dependencies import CurrentUser
from app.modules.export import service

router = APIRouter(tags=["Exportar dados"])


@router.get("/export")
def export_account(db: Db, user: CurrentUser):
    filename = f"devtrack-{date.today().isoformat()}.json"
    return JSONResponse(
        jsonable_encoder(service.export_account(db, user)),
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
