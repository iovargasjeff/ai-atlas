from os import getenv
from uuid import uuid4

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.engine import Engine
from sqlalchemy.exc import SQLAlchemyError

from app.core.db import get_engine


class ApiError(Exception):
    def __init__(self, status: int, code: str, message: str) -> None:
        self.status = status
        self.code = code
        self.message = message


def database() -> Engine:
    url = getenv("DATABASE_URL")
    if not url:
        raise ApiError(503, "database_unavailable", "El catálogo no está disponible.")
    return get_engine(url)


def install_errors(app: FastAPI) -> None:
    @app.exception_handler(ApiError)
    async def application_error(request: Request, error: ApiError) -> JSONResponse:
        headers = {"Retry-After": "60"} if error.status == 429 else None
        return JSONResponse(
            status_code=error.status,
            content={
                "code": error.code,
                "message": error.message,
                "request_id": uuid4().hex,
            },
            headers=headers,
        )

    @app.exception_handler(RequestValidationError)
    async def validation_error(
        request: Request, error: RequestValidationError
    ) -> JSONResponse:
        return await application_error(
            request, ApiError(422, "invalid_request", "Revisa los parámetros enviados.")
        )

    @app.exception_handler(SQLAlchemyError)
    async def database_error(request: Request, error: SQLAlchemyError) -> JSONResponse:
        return await application_error(
            request,
            ApiError(503, "database_unavailable", "El catálogo no está disponible."),
        )
