from typing import Annotated, Any

from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.engine import Engine

from app.core.api import ApiError, database

router = APIRouter(prefix="/v1/sources", tags=["sources"])


@router.get("/{source_id}")
def public_source(
    source_id: str, engine: Annotated[Engine, Depends(database)]
) -> dict[str, Any]:
    with engine.connect() as connection:
        row = (
            connection.execute(
                text("""
            SELECT id, publisher, canonical_url, kind, authority,
                   policy, policy_reviewed_at, revision
            FROM sources WHERE id = :id AND policy <> 'pending_review'
        """),
                {"id": source_id},
            )
            .mappings()
            .one_or_none()
        )
        if row is None:
            raise ApiError(404, "source_not_found", "La fuente no está disponible.")
        return dict(row)
