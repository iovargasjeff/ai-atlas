from functools import cache
from os import getenv

from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine


@cache
def get_engine(database_url: str) -> Engine:
    return create_engine(database_url, connect_args={"connect_timeout": 3})


def database_ready() -> bool:
    database_url = getenv("DATABASE_URL")
    if not database_url:
        return False
    vector_installed = text(
        "SELECT EXISTS (SELECT 1 FROM pg_extension WHERE extname = 'vector')"
    )
    with get_engine(database_url).connect() as connection:
        return connection.execute(vector_installed).scalar_one() is True
