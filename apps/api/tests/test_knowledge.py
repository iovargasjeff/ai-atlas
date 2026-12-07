from datetime import date
from os import getenv
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import text

from app.catalog.seed import load_seed_files, seed_catalog
from app.core.db import get_engine
from app.knowledge.service import Section, reindex_catalog, retrieve, split_section

SEEDS = Path(__file__).resolve().parents[3] / "data" / "seeds"


class FixtureEncoder:
    version = "fixture-v1"

    def __init__(self) -> None:
        self._token_ids: dict[str, int] = {}
        self._tokens: list[str] = []

    def tokenize(self, value: str) -> list[int]:
        ids = []
        for token in value.split():
            if token not in self._token_ids:
                self._token_ids[token] = len(self._tokens)
                self._tokens.append(token)
            ids.append(self._token_ids[token])
        return ids

    def decode(self, tokens: list[int]) -> str:
        return " ".join(self._tokens[index] for index in tokens)

    def embed(self, texts: list[str]) -> list[list[float]]:
        return [[1.0] + [0.0] * 1023 for _ in texts]


def test_token_windows_overlap() -> None:
    encoder = FixtureEncoder()
    chunks = split_section(Section("A", " ".join(map(str, range(800)))), encoder)
    assert [chunk.token_count for chunk in chunks] == [450, 420]
    assert chunks[0].content.split()[-70:] == chunks[1].content.split()[:70]


def test_real_postgres_retrieval_and_excluded_documents(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    url = getenv("ATLAS_TEST_DATABASE_URL")
    if not url:
        pytest.skip("Se requiere PostgreSQL temporal")
    monkeypatch.setenv("MIGRATION_DATABASE_URL", url)
    command.upgrade(Config("alembic.ini"), "head")
    engine = get_engine(url)
    sources, models = load_seed_files(SEEDS)
    seed_catalog(engine, sources, models)
    encoder = FixtureEncoder()
    assert reindex_catalog(engine, encoder, pending_only=True) == len(models.models)
    assert reindex_catalog(engine, encoder, pending_only=True) == 0
    for question, slug in (
        ("GPT-1", "openai/gpt-1"),
        ("SDXL", "stabilityai/sdxl-1.0-base"),
        ("Sora", "openai/sora"),
    ):
        assert retrieve(engine, encoder, question, slug=slug)
    assert not retrieve(engine, encoder, "GPT-1", modality="video", slug="openai/gpt-1")
    assert not retrieve(
        engine, encoder, "GPT-1", as_of=date(2017, 1, 1), slug="openai/gpt-1"
    )
    with engine.begin() as connection:
        connection.execute(
            text(
                "UPDATE documents SET state = 'rejected' "
                "WHERE source_id = 'gpt1-announcement'"
            )
        )
    assert not retrieve(engine, encoder, "GPT-1", slug="openai/gpt-1")
    reindex_catalog(engine, encoder, pending_only=False)
    assert not retrieve(engine, encoder, "GPT-1", slug="openai/gpt-1")
