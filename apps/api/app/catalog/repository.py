import json
from datetime import date
from typing import Any
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.engine import Connection, RowMapping

from app.catalog.schemas import ModelSeed
from app.sources.schemas import Source


def save_source(connection: Connection, source: Source, observed_on: date) -> None:
    connection.execute(
        text("""
            INSERT INTO sources(id, publisher, canonical_url, kind, authority, policy,
                                policy_reviewed_at, revision)
            VALUES (:id, :publisher, :url, :kind, 'primary', :policy,
                    :observed_on, :revision)
            ON CONFLICT (id) DO NOTHING
        """),
        {
            "id": source.id,
            "publisher": source.publisher,
            "url": str(source.url),
            "kind": source.kind,
            "policy": source.content_policy,
            "observed_on": observed_on,
            "revision": source.revision,
        },
    )


def save_model(connection: Connection, model: ModelSeed, observed_on: date) -> None:
    model_id: UUID = connection.execute(
        text("""
            WITH organization AS (
                INSERT INTO organizations(slug, name) VALUES (:organization, :publisher)
                ON CONFLICT (slug) DO UPDATE SET name = EXCLUDED.name
                RETURNING id
            ), family AS (
                INSERT INTO model_families(organization_id, slug, name)
                SELECT id, :family, :family_name FROM organization
                ON CONFLICT (organization_id, slug) DO UPDATE SET name = EXCLUDED.name
                RETURNING id
            )
            INSERT INTO models(family_id, slug, name, version, variant,
                               release_status, reviewed_at)
            SELECT id, :slug, :name, :version, :variant, :status, :observed_on
            FROM family
            ON CONFLICT (slug) DO UPDATE
            SET name = EXCLUDED.name
            WHERE models.family_id = EXCLUDED.family_id
              AND models.version = EXCLUDED.version
              AND models.variant IS NOT DISTINCT FROM EXCLUDED.variant
            RETURNING id
        """),
        {
            **model.model_dump(),
            "status": model.event.event_type,
            "observed_on": observed_on,
        },
    ).scalar_one()
    for alias in model.aliases:
        _save_alias(connection, model_id, alias)
    connection.execute(
        text("""
            INSERT INTO model_modalities(model_id, direction, modality)
            VALUES (:model_id, :direction, :modality) ON CONFLICT DO NOTHING
        """),
        [
            {"model_id": model_id, "direction": direction, "modality": modality}
            for direction, modalities in (
                ("input", model.inputs),
                ("output", model.outputs),
            )
            for modality in modalities
        ],
    )
    connection.execute(
        text("""
            INSERT INTO model_events(
                model_id, event_type, event_date, date_precision, source_id
            )
            VALUES (:model_id, :event_type, :date, :precision, :source_id)
            ON CONFLICT DO NOTHING
        """),
        {**model.event.model_dump(), "model_id": model_id},
    )
    _save_fact(connection, model_id, "summary", model.summary, model.event.source_id)
    if model.weights_access is not None:
        _save_fact(
            connection,
            model_id,
            "weights_access",
            model.weights_access,
            model.event.source_id,
            observed_on,
        )
    if model.license_id is not None and model.license_source_id is not None:
        _save_fact(
            connection,
            model_id,
            "license_id",
            model.license_id,
            model.license_source_id,
            observed_on if model.event.event_type == "hub_registered" else None,
        )


def _save_alias(connection: Connection, model_id: UUID, alias: str) -> None:
    connection.execute(
        text("""
            INSERT INTO model_aliases(model_id, namespace, alias)
            VALUES (:model_id, 'atlas', :alias)
            ON CONFLICT (namespace, alias) DO UPDATE SET alias = EXCLUDED.alias
            WHERE model_aliases.model_id = EXCLUDED.model_id
            RETURNING id
        """),
        {"model_id": model_id, "alias": alias},
    ).scalar_one()


def _save_fact(
    connection: Connection,
    model_id: UUID,
    field: str,
    value: str,
    source_id: str,
    valid_from: date | None = None,
) -> None:
    connection.execute(
        text("""
            INSERT INTO model_facts (
                model_id, field, value, source_id, review_status, valid_from
            )
            VALUES (:model_id, :field, CAST(:value AS jsonb), :source_id,
                    'approved', :valid_from)
            ON CONFLICT DO NOTHING
        """),
        {
            "model_id": model_id,
            "field": field,
            "value": json.dumps(value),
            "source_id": source_id,
            "valid_from": valid_from,
        },
    )


def get_model(connection: Connection, slug: str) -> RowMapping | None:
    return (
        connection.execute(
            text("""
            SELECT m.slug, m.name, m.version, m.variant, m.release_status,
                   o.name AS organization, f.name AS family
            FROM models m
            JOIN model_families f ON f.id = m.family_id
            JOIN organizations o ON o.id = f.organization_id
            WHERE m.slug = :slug AND m.reviewed_at IS NOT NULL
        """),
            {"slug": slug},
        )
        .mappings()
        .one_or_none()
    )


def get_model_facts(connection: Connection, slug: str) -> list[dict[str, Any]]:
    rows = connection.execute(
        text("""
            SELECT f.field, f.value, f.unit, f.observed_at, s.canonical_url
            FROM model_facts f
            JOIN sources s ON s.id = f.source_id
            JOIN models m ON m.id = f.model_id
            WHERE m.slug = :slug AND m.reviewed_at IS NOT NULL
              AND f.review_status = 'approved'
            ORDER BY f.field, f.observed_at, f.id
        """),
        {"slug": slug},
    ).mappings()
    return [dict(row) for row in rows]
