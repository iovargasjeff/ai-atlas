from pathlib import Path
from uuid import UUID

import httpx
import pytest
from sqlalchemy import text

from app.catalog.seed import load_seed_files, seed_catalog
from app.core.db import get_engine
from app.ingestion import http
from app.ingestion.adapters import openrouter_model, source_adapters
from app.ingestion.http import ExtractError
from app.ingestion.parsers import parse_local_document
from app.ingestion.service import approve_candidate, stage_source

SEEDS = Path(__file__).resolve().parents[3] / "data" / "seeds"


def test_retry_precedes_success_without_following_redirects(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    statuses = iter([429, 503, 200, 307])
    delays: list[float] = []

    def reply(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            next(statuses),
            content=b"ok",
            headers={"Retry-After": "1", "Location": "https://example.com"},
        )

    monkeypatch.setattr(http, "sleep", delays.append)
    with httpx.Client(transport=httpx.MockTransport(reply)) as client:
        assert http.fetch(client, "https://example.org") == b"ok"
        assert delays == [1, 1]
        with pytest.raises(ExtractError, match="http_307"):
            http.fetch(client, "https://example.org")


def test_timeout_exhaustion_and_schema_changes(monkeypatch: pytest.MonkeyPatch) -> None:
    def timeout(request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("timeout", request=request)

    monkeypatch.setattr(http, "sleep", lambda _: None)
    with httpx.Client(transport=httpx.MockTransport(timeout)) as client:
        with pytest.raises(ExtractError, match="timeout"):
            http.fetch(client, "https://example.org")
    with pytest.raises(ExtractError, match="unexpected_provider_schema"):
        openrouter_model({"data": {}}, "made-up/id")


def test_parses_authorized_local_html_and_markdown(tmp_path: Path) -> None:
    html = tmp_path / "document.html"
    html.write_text("<p>Contenido</p><script>script</script>", encoding="utf-8")
    assert parse_local_document(html) == [{"section": 1, "text": "Contenido"}]
    markdown = tmp_path / "document.md"
    markdown.write_text("Sección 1\n\nSección 2", encoding="utf-8")
    assert len(parse_local_document(markdown)) == 2


def test_repeatable_ingestion_preserves_catalog(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    from os import getenv

    from alembic import command
    from alembic.config import Config

    url = getenv("ATLAS_TEST_DATABASE_URL")
    if not url:
        pytest.skip("Se requiere PostgreSQL temporal")
    monkeypatch.setenv("MIGRATION_DATABASE_URL", url)
    command.upgrade(Config("alembic.ini"), "head")
    engine = get_engine(url)
    sources, models = load_seed_files(SEEDS)
    seed_catalog(engine, sources, models)
    source = next(entry for entry in sources.sources if entry.adapter == "huggingface")

    def mocked(request: httpx.Request) -> httpx.Response:
        assert request.url.host == "huggingface.co"
        return httpx.Response(
            200, json={"id": source.external_id, "sha": "revision-fixture"}
        )

    with httpx.Client(transport=httpx.MockTransport(mocked)) as client:
        adapter = source_adapters(client, tmp_path)["huggingface"]
        assert stage_source(engine, source, adapter) == ("success", True)
        assert stage_source(engine, source, adapter) == ("success", False)
    with httpx.Client(
        transport=httpx.MockTransport(lambda _: httpx.Response(403))
    ) as client:
        adapter = source_adapters(client, tmp_path)["huggingface"]
        assert stage_source(engine, source, adapter) == ("http_403", False)
    with engine.connect() as connection:
        assert connection.scalar(text("SELECT count(*) FROM models")) == len(
            models.models
        )
        candidate: UUID = connection.execute(
            text("SELECT id FROM ingestion_candidates WHERE source_id = :source"),
            {"source": source.id},
        ).scalar_one()
        assert (
            connection.scalar(
                text("SELECT count(*) FROM ingestion_runs WHERE status = 'failed'")
            )
            == 1
        )
    approve_candidate(engine, candidate, "wan/wan2.1-t2v-1.3b", SEEDS)
    with engine.connect() as connection:
        assert (
            connection.scalar(
                text("SELECT review_status FROM ingestion_candidates WHERE id = :id"),
                {"id": candidate},
            )
            == "approved"
        )
