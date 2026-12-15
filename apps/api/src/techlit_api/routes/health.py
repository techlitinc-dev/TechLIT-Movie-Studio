from fastapi import APIRouter
from sqlalchemy import text

from techlit_api import __version__
from techlit_api.database import engine
from techlit_api.schemas import HealthStatus

router = APIRouter(tags=["health"])


@router.get("/health/live", response_model=HealthStatus)
async def live() -> HealthStatus:
    return HealthStatus(status="ok", service="techlit-api")


@router.get("/health/ready", response_model=HealthStatus)
async def ready() -> HealthStatus:
    with engine.connect() as connection:
        connection.execute(text("SELECT 1"))
    return HealthStatus(status="ok", service="techlit-api")


@router.get("/version")
async def version() -> dict[str, str]:
    return {"service": "techlit-api", "version": __version__}
