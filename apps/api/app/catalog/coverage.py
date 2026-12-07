import json
from os import getenv

from sqlalchemy import text
from sqlalchemy.engine import Engine

from app.core.db import get_engine


def report(engine: Engine) -> dict[str, object]:
    with engine.connect() as connection:
        totals = (
            connection.execute(
                text("""
            SELECT count(*) AS total,
                count(*) FILTER (WHERE NOT EXISTS (
                    SELECT 1 FROM model_facts f WHERE f.model_id = m.id
                      AND f.field = 'license_id' AND f.review_status = 'approved'
                )) AS missing_license,
                count(*) FILTER (WHERE NOT EXISTS (
                    SELECT 1 FROM model_facts f WHERE f.model_id = m.id
                      AND f.field = 'weights_access' AND f.review_status = 'approved'
                )) AS missing_weights_access,
                count(*) FILTER (WHERE NOT EXISTS (
                    SELECT 1 FROM model_events e JOIN sources s ON s.id = e.source_id
                    WHERE e.model_id = m.id AND s.policy <> 'pending_review'
                )) AS missing_cited_events
            FROM models m WHERE m.reviewed_at IS NOT NULL
        """)
            )
            .mappings()
            .one()
        )
        groups = connection.execute(
            text("""
            SELECT EXTRACT(YEAR FROM e.event_date)::int AS year,
                   e.event_type AS event_kind,
                   mm.modality,
                   COALESCE(f.value #>> '{}', 'unknown') AS weights_access,
                   count(DISTINCT m.id) AS models
            FROM models m JOIN model_modalities mm
                ON mm.model_id = m.id AND mm.direction = 'output'
            JOIN LATERAL (
                SELECT event_date, event_type FROM model_events
                WHERE model_id = m.id ORDER BY event_date, id LIMIT 1
            ) e ON true
            LEFT JOIN LATERAL (
                SELECT value FROM model_facts WHERE model_id = m.id
                  AND field = 'weights_access' AND review_status = 'approved'
                ORDER BY observed_at DESC, id DESC LIMIT 1
            ) f ON true
            WHERE m.reviewed_at IS NOT NULL
            GROUP BY 1, 2, 3, 4 ORDER BY 1, 2, 3, 4
        """)
        ).mappings()
        review = connection.execute(
            text("""
            SELECT review_status, count(*) AS candidates
            FROM ingestion_candidates GROUP BY 1 ORDER BY 1
        """)
        ).mappings()
        runs = connection.execute(
            text("""
            SELECT status, count(*) AS runs FROM ingestion_runs GROUP BY 1 ORDER BY 1
        """)
        ).mappings()
        return {
            **dict(totals),
            "coverage": [dict(row) for row in groups],
            "review": [dict(row) for row in review],
            "runs": [dict(row) for row in runs],
        }


def main() -> None:
    url = getenv("DATABASE_URL")
    if not url:
        raise SystemExit("Configura DATABASE_URL para generar el reporte.")
    print(json.dumps(report(get_engine(url)), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
