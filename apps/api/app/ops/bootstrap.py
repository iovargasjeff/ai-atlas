"""Migrate and seed the database before starting production services."""

from os import environ
from pathlib import Path

import psycopg
from alembic import command
from alembic.config import Config
from psycopg import sql

from app.catalog.seed import load_seed_files, seed_catalog
from app.core.db import get_engine

READ_TABLES = (
    "organizations, model_families, models, sources, model_aliases, model_modalities, "
    "model_events, model_facts, offers, price_observations, benchmark_observations, "
    "documents, document_models, chunks"
)


def main() -> None:
    url = environ["DATABASE_URL"]
    command.upgrade(Config("alembic.ini"), "head")
    seed_catalog(get_engine(url), *load_seed_files(Path("/seeds")))
    with psycopg.connect(url.replace("postgresql+psycopg:", "postgresql:", 1)) as db:
        db.execute("REVOKE CREATE ON SCHEMA public FROM PUBLIC")
        db.execute("REVOKE CONNECT, TEMP ON DATABASE atlas FROM PUBLIC")
        for role, password_env in (
            ("atlas_api", "ATLAS_DB_API_PASSWORD"),
            ("atlas_etl", "ATLAS_DB_ETL_PASSWORD"),
        ):
            identifier = sql.Identifier(role)
            if (
                db.execute(
                    "SELECT 1 FROM pg_roles WHERE rolname = %s", (role,)
                ).fetchone()
                is None
            ):
                db.execute(sql.SQL("CREATE ROLE {} LOGIN").format(identifier))
            db.execute(
                sql.SQL("ALTER ROLE {} PASSWORD {}").format(
                    identifier, sql.Literal(environ[password_env])
                )
            )
            db.execute(
                sql.SQL("GRANT CONNECT ON DATABASE atlas TO {}").format(identifier)
            )
            db.execute(sql.SQL("GRANT USAGE ON SCHEMA public TO {}").format(identifier))
        db.execute(
            sql.SQL("GRANT SELECT ON {} TO atlas_api").format(sql.SQL(READ_TABLES))
        )
        db.execute("GRANT SELECT, INSERT, UPDATE, DELETE ON chat_usage TO atlas_api")
        db.execute("GRANT SELECT ON sources TO atlas_etl")
        db.execute(
            "GRANT INSERT (id, publisher, canonical_url, kind, authority, policy, "
            "policy_reviewed_at, revision) ON sources TO atlas_etl"
        )
        db.execute("GRANT UPDATE (last_success_at) ON sources TO atlas_etl")
        db.execute(
            "GRANT SELECT, INSERT, UPDATE ON ingestion_runs, ingestion_candidates "
            "TO atlas_etl"
        )
    print("Migraciones, snapshot y permisos de AI Atlas verificados.")


if __name__ == "__main__":
    main()
