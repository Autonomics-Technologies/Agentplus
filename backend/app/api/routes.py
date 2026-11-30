from fastapi import APIRouter
from fastapi.responses import JSONResponse

from app.core.database import check_database_connection

router = APIRouter()


@router.get("/")
def read_root() -> dict[str, str]:
    return {"service": "AgentPulse API", "status": "running"}


@router.get("/health")
def read_health() -> JSONResponse:
    if not check_database_connection():
        return JSONResponse(
            status_code=503,
            content={"status": "degraded", "database": "unavailable"},
        )
    return JSONResponse(
        status_code=200,
        content={"status": "healthy", "database": "connected"},
    )
