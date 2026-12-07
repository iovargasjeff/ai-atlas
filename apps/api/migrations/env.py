from os import environ

from alembic import context
from sqlalchemy import create_engine
from sqlalchemy.pool import NullPool

url = environ.get("MIGRATION_DATABASE_URL") or environ.get("DATABASE_URL")
if not url:
    raise RuntimeError("Configura MIGRATION_DATABASE_URL o DATABASE_URL.")

if context.is_offline_mode():
    context.configure(url=url, literal_binds=True, dialect_opts={"paramstyle": "named"})
    with context.begin_transaction():
        context.run_migrations()
else:
    engine = create_engine(url, poolclass=NullPool)
    with engine.connect() as connection:
        context.configure(connection=connection)
        with context.begin_transaction():
            context.run_migrations()
    engine.dispose()
