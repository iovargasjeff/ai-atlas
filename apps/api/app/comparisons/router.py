from collections import defaultdict
from datetime import date
from typing import Annotated, Any, Literal, Self

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field, model_validator
from sqlalchemy import text
from sqlalchemy.engine import Connection, Engine

from app.catalog import queries
from app.core.api import ApiError, database
from app.sources.schemas import CanonicalSlug

router = APIRouter(prefix="/v1", tags=["comparisons"])
Metric = Literal["release_date", "license", "modalities", "prices", "benchmarks"]
DEFAULT_METRICS: tuple[Metric, ...] = ("release_date", "license", "modalities")


class CompareRequest(BaseModel):
    models: list[CanonicalSlug] = Field(min_length=2, max_length=4)
    metrics: list[Metric] = Field(
        default_factory=lambda: list(DEFAULT_METRICS),
        min_length=1,
        max_length=5,
    )
    as_of: date | None = None

    @model_validator(mode="after")
    def distinct_models(self) -> Self:
        if len(set(self.models)) != len(self.models):
            raise ValueError("Selecciona modelos distintos.")
        return self


def observations(
    connection: Connection, slugs: list[str], kind: str, as_of: date | None
) -> list[dict[str, Any]]:
    if kind == "prices":
        fields = """
            o.provider AS evaluator, p.metric, NULL::text AS version,
            p.amount::text AS value, p.currency, p.unit, p.conditions,
            p.observed_at, p.source_id, o.provider_model_id AS offer
        """
        relation = (
            "JOIN offers o ON o.model_id = m.id "
            "JOIN price_observations p ON p.offer_id = o.id"
        )
    else:
        fields = """
            p.evaluator, p.benchmark AS metric, p.benchmark_version AS version,
            p.score::text AS value, NULL::text AS currency, p.unit, p.conditions,
            p.observed_at, p.source_id, NULL::text AS offer
        """
        relation = "JOIN benchmark_observations p ON p.model_id = m.id"
    result = connection.execute(
        text(f"""
        SELECT m.slug, {fields}, s.canonical_url AS source_url
        FROM models m {relation}
        JOIN sources s ON s.id = p.source_id
        WHERE m.slug = ANY(:slugs) AND m.reviewed_at IS NOT NULL
          AND s.policy <> 'pending_review'
          AND (CAST(:as_of AS date) IS NULL OR p.observed_at::date <= :as_of)
        ORDER BY p.observed_at DESC, p.id DESC
    """),
        {"slugs": slugs, "as_of": as_of},
    ).mappings()
    return [dict(row) for row in result]


@router.post("/compare")
def compare(
    body: CompareRequest,
    engine: Annotated[Engine, Depends(database)],
) -> dict[str, Any]:
    with engine.connect() as connection:
        rows = []
        for slug in body.models:
            profile = queries.profile(connection, slug)
            if profile is None:
                raise ApiError(
                    404, "model_not_found", "Un modelo no está en el catálogo."
                )
            timeline = queries.timeline(
                connection, slug=slug, as_of=body.as_of, limit=1
            )
            event = dict(timeline[0]) if timeline else None
            facts = {
                row.field: dict(row)
                for row in queries.model_facts(connection, slug, body.as_of)
            }
            rows.append(
                {
                    "slug": slug,
                    "name": profile.name,
                    "release_date": event if "release_date" in body.metrics else None,
                    "license": facts.get("license_id")
                    if "license" in body.metrics
                    else None,
                    "modalities": (profile.outputs if event else None)
                    if "modalities" in body.metrics
                    else None,
                }
            )

        grouped: dict[
            tuple[object, ...], dict[tuple[str, str | None], dict[str, Any]]
        ] = defaultdict(dict)
        for kind in ("prices", "benchmarks"):
            if kind not in body.metrics:
                continue
            for item in observations(connection, body.models, kind, body.as_of):
                # An unknown benchmark version cannot establish compatibility.
                version_scope = (
                    item["slug"]
                    if kind == "benchmarks" and not item["version"]
                    else None
                )
                key = (
                    kind,
                    item["metric"],
                    item["evaluator"],
                    item["version"],
                    item["currency"],
                    item["unit"],
                    tuple(sorted(item["conditions"].items(), key=lambda pair: pair[0])),
                    version_scope,
                )
                stable_key = (*key[:6], str(key[6]), key[7])
                grouped[stable_key].setdefault((item["slug"], item["offer"]), item)
        return {
            "models": rows,
            "observations": [
                {
                    "kind": key[0],
                    "metric": key[1],
                    "evaluator": key[2],
                    "version": key[3],
                    "currency": key[4],
                    "unit": key[5],
                    "items": list(items.values()),
                    "comparable": len({item["slug"] for item in items.values()}) > 1,
                }
                for key, items in grouped.items()
            ],
            "metrics": body.metrics,
            "as_of": body.as_of,
        }
