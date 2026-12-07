"""Set up the restricted login for the disposable audit database."""

from os import environ

from sqlalchemy import create_engine, text

engine = create_engine(environ["DATABASE_URL"])
with engine.begin() as connection:
    connection.execute(text("CREATE ROLE atlas_etl LOGIN"))
    connection.execute(text("""
        GRANT SELECT, INSERT ON sources, ingestion_runs, ingestion_candidates TO atlas_etl
    """))
    connection.execute(text("GRANT UPDATE (last_success_at) ON sources TO atlas_etl"))
