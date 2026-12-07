from datetime import date
from typing import Annotated, Any, Literal

from fastapi import APIRouter, Depends, Query
from sqlalchemy.engine import Engine

from app.catalog import queries
from app.catalog.schemas import Modality
from app.core.api import ApiError, database

router = APIRouter(prefix="/v1", tags=["catalog"])
Database = Annotated[Engine, Depends(database)]
PageSize = Annotated[int, Query(ge=1, le=100)]
Offset = Annotated[int, Query(ge=0, le=10000)]


@router.get("/models")
def models(
    engine: Database,
    q: Annotated[str, Query(max_length=120)] = "",
    modality: Modality | None = None,
    organization: str | None = None,
    openness: Literal["public", "gated", "unavailable", "unknown"] | None = None,
    year: Annotated[int | None, Query(ge=2018, le=2200)] = None,
    order: Literal["recent", "oldest", "name"] = "recent",
    limit: PageSize = 25,
    offset: Offset = 0,
) -> dict[str, Any]:
    with engine.connect() as connection:
        rows, total = queries.list_catalog(
            connection,
            q=q.strip(),
            modality=modality,
            organization=organization,
            openness=openness,
            year=year,
            order=order,
            limit=limit,
            offset=offset,
        )
        return {
            "items": [
                {k: v for k, v in row.items() if k not in {"id", "reviewed_at"}}
                for row in rows
            ],
            "total": total,
            "limit": limit,
            "offset": offset,
            "data_as_of": queries.snapshot_date(connection),
        }


@router.get("/models/{slug:path}")
def model(engine: Database, slug: str) -> dict[str, Any]:
    with engine.connect() as connection:
        result = queries.profile(connection, slug)
        if result is None:
            raise ApiError(404, "model_not_found", "El modelo no está en el catálogo.")
        return {
            **{k: v for k, v in result.items() if k not in {"id", "reviewed_at"}},
            "facts": [dict(row) for row in queries.model_facts(connection, slug)],
            "events": [dict(row) for row in queries.timeline(connection, slug=slug)],
            "variants": [dict(row) for row in queries.variants(connection, slug)],
        }


@router.get("/timeline")
def timeline(
    engine: Database,
    modality: Modality | None = None,
    as_of: date | None = None,
    limit: PageSize = 100,
    offset: Offset = 0,
) -> dict[str, Any]:
    with engine.connect() as connection:
        items = queries.timeline(
            connection, modality=modality, as_of=as_of, limit=limit + 1, offset=offset
        )
        return {
            "items": [dict(row) for row in items[:limit]],
            "has_more": len(items) > limit,
        }
