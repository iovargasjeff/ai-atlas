from datetime import date

from sqlalchemy import text
from sqlalchemy.engine import Connection, RowMapping

_BASE = """
    SELECT m.id, m.slug, m.name, m.version, m.variant, m.reviewed_at,
           o.slug AS organization_slug, o.name AS organization, f.name AS family,
           ARRAY(SELECT modality FROM model_modalities mm WHERE mm.model_id = m.id
                 AND mm.direction = 'output' ORDER BY modality) AS outputs,
           event.event_date, event.date_precision, event.event_type,
           (SELECT value #>> '{}' FROM model_facts
            WHERE model_id = m.id AND field = 'summary' AND review_status = 'approved'
            ORDER BY observed_at DESC, id DESC LIMIT 1) AS summary,
           (SELECT value #>> '{}' FROM model_facts
            WHERE model_id = m.id AND field = 'license_id'
              AND review_status = 'approved'
            ORDER BY observed_at DESC, id DESC LIMIT 1) AS license_id,
           COALESCE((SELECT value #>> '{}' FROM model_facts
                     WHERE model_id = m.id AND field = 'weights_access'
                       AND review_status = 'approved'
                     ORDER BY observed_at DESC, id DESC LIMIT 1),
                     'unknown') AS weights_access
    FROM models m
    JOIN model_families f ON f.id = m.family_id
    JOIN organizations o ON o.id = f.organization_id
    LEFT JOIN LATERAL (
        SELECT event_date, date_precision, event_type
        FROM model_events WHERE model_id = m.id
        ORDER BY event_date, id LIMIT 1
    ) event ON true
    WHERE m.reviewed_at IS NOT NULL
"""

_FILTERS = """
    AND (:q = '' OR strpos(lower(name), lower(:q)) > 0
         OR strpos(lower(slug), lower(:q)) > 0
         OR strpos(lower(organization), lower(:q)) > 0
         OR EXISTS (SELECT 1 FROM model_aliases a WHERE a.model_id = reviewed.id
                    AND strpos(lower(a.alias), lower(:q)) > 0))
    AND (CAST(:modality AS text) IS NULL OR :modality = ANY(outputs))
    AND (CAST(:organization AS text) IS NULL OR organization_slug = :organization)
    AND (CAST(:openness AS text) IS NULL OR weights_access = :openness)
    AND (CAST(:year AS integer) IS NULL OR EXTRACT(YEAR FROM event_date) = :year)
"""

_ORDERING = {
    "recent": "event_date DESC NULLS LAST, slug",
    "oldest": "event_date ASC NULLS LAST, slug",
    "name": "name, slug",
}


def list_catalog(
    connection: Connection,
    *,
    q: str,
    modality: str | None,
    organization: str | None,
    openness: str | None,
    year: int | None,
    order: str,
    limit: int,
    offset: int,
) -> tuple[list[RowMapping], int]:
    args = {
        "q": q,
        "modality": modality,
        "organization": organization,
        "openness": openness,
        "year": year,
        "limit": limit,
        "offset": offset,
    }
    base = f"WITH reviewed AS ({_BASE}) SELECT "
    count = connection.execute(
        text(base + f"count(*) FROM reviewed WHERE true {_FILTERS}"), args
    ).scalar_one()
    rows = (
        connection.execute(
            text(
                base
                + f"""
            * FROM reviewed WHERE true {_FILTERS}
            ORDER BY {_ORDERING[order]} LIMIT :limit OFFSET :offset
        """
            ),
            args,
        )
        .mappings()
        .all()
    )
    return list(rows), int(count)


def profile(connection: Connection, slug: str) -> RowMapping | None:
    return (
        connection.execute(
            text(
                f"WITH reviewed AS ({_BASE}) SELECT * FROM reviewed WHERE slug = :slug"
            ),
            {"slug": slug},
        )
        .mappings()
        .one_or_none()
    )


def variants(connection: Connection, slug: str) -> list[RowMapping]:
    result = connection.execute(
        text("""
        SELECT v.slug, v.name, v.version, v.variant
        FROM models m JOIN models v ON v.family_id = m.family_id AND v.id <> m.id
        WHERE m.slug = :slug AND v.reviewed_at IS NOT NULL ORDER BY v.slug
    """),
        {"slug": slug},
    )
    return list(result.mappings())


def timeline(
    connection: Connection,
    *,
    slug: str | None = None,
    modality: str | None = None,
    as_of: date | None = None,
    limit: int = 100,
    offset: int = 0,
) -> list[RowMapping]:
    result = connection.execute(
        text("""
        SELECT m.slug, m.name, e.event_date, e.date_precision, e.event_type,
               s.id AS source_id, s.canonical_url AS source_url
        FROM model_events e
        JOIN models m ON m.id = e.model_id
        JOIN sources s ON s.id = e.source_id
        WHERE m.reviewed_at IS NOT NULL AND s.policy <> 'pending_review'
          AND (CAST(:slug AS text) IS NULL OR m.slug = :slug)
          AND (CAST(:as_of AS date) IS NULL OR e.event_date <= :as_of)
          AND (CAST(:modality AS text) IS NULL OR EXISTS (
              SELECT 1 FROM model_modalities mm WHERE mm.model_id = m.id
                AND mm.direction = 'output' AND mm.modality = :modality))
        ORDER BY e.event_date, e.id LIMIT :limit OFFSET :offset
    """),
        {
            "slug": slug,
            "modality": modality,
            "as_of": as_of,
            "limit": limit,
            "offset": offset,
        },
    )
    return list(result.mappings())


def model_facts(
    connection: Connection, slug: str, as_of: date | None = None
) -> list[RowMapping]:
    result = connection.execute(
        text("""
        SELECT DISTINCT ON (f.field)
               f.field, f.value, f.unit, s.id AS source_id,
               s.canonical_url AS source_url,
               f.locator, f.valid_from
        FROM model_facts f JOIN sources s ON s.id = f.source_id
        JOIN models m ON m.id = f.model_id
        WHERE m.slug = :slug AND m.reviewed_at IS NOT NULL
          AND f.review_status = 'approved' AND s.policy <> 'pending_review'
          AND (CAST(:as_of AS date) IS NULL OR COALESCE(f.valid_from, (
              SELECT min(event_date) FROM model_events WHERE model_id = m.id
          )) <= :as_of)
        ORDER BY f.field, f.valid_from DESC NULLS LAST, f.observed_at DESC, f.id DESC
    """),
        {"slug": slug, "as_of": as_of},
    )
    return list(result.mappings())


def alias_rows(connection: Connection) -> list[RowMapping]:
    result = connection.execute(
        text("""
        SELECT slug, name AS label FROM models WHERE reviewed_at IS NOT NULL
        UNION SELECT m.slug, a.alias AS label FROM model_aliases a
        JOIN models m ON m.id = a.model_id WHERE m.reviewed_at IS NOT NULL
        UNION SELECT slug, slug AS label FROM models WHERE reviewed_at IS NOT NULL
    """)
    )
    return list(result.mappings())


def snapshot_date(connection: Connection) -> date | None:
    result = connection.execute(
        text("SELECT max(reviewed_at)::date FROM models")
    ).scalar_one()
    return result if isinstance(result, date) else None
