from datetime import date
from os import getenv
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from app.catalog.coverage import report
from app.catalog.repository import get_model, get_model_facts
from app.catalog.seed import load_seed_files, seed_catalog
from app.core.db import get_engine

SEEDS = Path(__file__).resolve().parents[3] / "data" / "seeds"


def test_manifest_contains_reviewed_historical_profiles() -> None:
    sources, models = load_seed_files(SEEDS)
    assert len(models.models) >= 15
    assert {output for model in models.models for output in model.outputs} == {
        "text",
        "image",
        "video",
    }
    assert min(model.event.date for model in models.models) == date(2018, 6, 11)
    assert all(source.content_policy != "pending_review" for source in sources.sources)


def test_migration_seed_identity_and_provenance(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    database_url = getenv("ATLAS_TEST_DATABASE_URL")
    if not database_url:
        pytest.skip("Se requiere una base PostgreSQL temporal para esta integración")
    monkeypatch.setenv("MIGRATION_DATABASE_URL", database_url)
    config = Config("alembic.ini")
    command.upgrade(config, "head")
    engine = get_engine(database_url)
    sources, models = load_seed_files(SEEDS)
    seed_catalog(engine, sources, models)

    def catalog_counts() -> tuple[int, int, int]:
        with engine.connect() as connection:
            row = connection.execute(
                text("""
                SELECT (SELECT count(*) FROM models) AS models,
                       (SELECT count(*) FROM model_facts) AS facts,
                       (SELECT count(*) FROM model_events) AS events
            """)
            ).one()
            return row.models, row.facts, row.events

    initial_counts = catalog_counts()
    seed_catalog(engine, sources, models)
    assert catalog_counts() == initial_counts
    assert initial_counts[0] == len(models.models)
    coverage = report(engine)
    assert coverage["total"] == 100
    assert coverage["missing_cited_events"] == 0
    with engine.connect() as connection:
        profile = get_model(connection, "openai/gpt-1")
        assert profile is not None and profile["name"] == "GPT-1"
        assert get_model(connection, "bfl/flux.1-dev") != get_model(
            connection, "bfl/flux.1-schnell"
        )
        assert get_model_facts(connection, "openai/gpt-1")[0]["canonical_url"] == (
            "https://openai.com/index/language-unsupervised/"
        )
        assert all(
            fact["field"] != "license_id"
            for fact in get_model_facts(connection, "openai/gpt-1")
        )
    with pytest.raises(IntegrityError), engine.begin() as connection:
        connection.execute(
            text("""
            INSERT INTO model_events(
                model_id, event_type, event_date, date_precision, source_id
            )
            SELECT id, 'released', DATE '2018-06-11', 'day', 'missing-source'
            FROM models WHERE slug = 'openai/gpt-1'
        """)
        )
    command.downgrade(config, "base")
    command.upgrade(config, "head")
    seed_catalog(engine, sources, models)
    assert catalog_counts() == initial_counts
