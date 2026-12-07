from typing import Literal
from uuid import uuid4

from fastapi import APIRouter, Response, status
from pydantic import BaseModel
from sqlalchemy.exc import SQLAlchemyError

from app.core.db import database_ready

router = APIRouter(prefix="/health", tags=["ops"])


class HealthStatus(BaseModel):
    status: Literal["ok"] = "ok"


class HealthError(BaseModel):
    code: Literal["database_unavailable"] = "database_unavailable"
    message: str = "La base de datos no está lista."
    request_id: str


@router.get("/live")
def live() -> HealthStatus:
    return HealthStatus()


@router.get(
    "/ready", response_model=HealthStatus, responses={503: {"model": HealthError}}
)
def ready() -> HealthStatus | Response:
    try:
        if database_ready():
            return HealthStatus()
    except SQLAlchemyError:
        pass
    error = HealthError(request_id=uuid4().hex)
    return Response(
        error.model_dump_json(),
        status.HTTP_503_SERVICE_UNAVAILABLE,
        media_type="application/json",
    )
