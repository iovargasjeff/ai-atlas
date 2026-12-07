from hashlib import sha256
from os import getenv
from secrets import compare_digest

from fastapi import Request
from sqlalchemy import text
from sqlalchemy.engine import Engine

from app.core.api import ApiError


def check_service(request: Request) -> str:
    token = getenv("ATLAS_SERVICE_TOKEN", "")
    host = request.client.host if request.client else "local"
    if token:
        supplied = request.headers.get("x-atlas-service-token", "")
        if not compare_digest(supplied.encode(), token.encode()):
            raise ApiError(
                401, "unauthorized", "La solicitud requiere acceso autorizado."
            )
        host = request.headers.get("x-atlas-client", host)[:100]
    return sha256(f"atlas:{token}:{host}".encode()).hexdigest()


def charge_quota(engine: Engine, actor: str) -> None:
    limit = max(int(getenv("CHAT_DAILY_LIMIT") or "200"), 1)
    client_limit = min(limit, 20)
    with engine.begin() as connection:
        connection.execute(
            text("""
            DELETE FROM chat_usage WHERE day < CURRENT_DATE - 7
        """)
        )
        for key, cap in (("global", limit), (actor, client_limit)):
            result = connection.execute(
                text("""
                INSERT INTO chat_usage(day, actor, calls)
                VALUES (CURRENT_DATE, :actor, 1)
                ON CONFLICT (day, actor) DO UPDATE SET calls = chat_usage.calls + 1
                WHERE chat_usage.calls < :cap RETURNING calls
            """),
                {"actor": key, "cap": cap},
            ).scalar_one_or_none()
            if result is None:
                raise ApiError(
                    429, "chat_rate_limit", "Se alcanzó el límite diario de consultas."
                )
