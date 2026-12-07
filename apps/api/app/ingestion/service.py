import hashlib
import json
from datetime import date
from pathlib import Path
from time import sleep
from uuid import UUID

import httpx
from sqlalchemy import text
from sqlalchemy.engine import Engine

from app.catalog.repository import save_model, save_source
from app.catalog.seed import load_seed_files
from app.ingestion.adapters import SourceAdapter
from app.ingestion.http import ExtractError
from app.sources.schemas import Source


def stage_source(
    engine: Engine, source: Source, adapter: SourceAdapter
) -> tuple[str, bool]:
    if not source.enabled or source.content_policy == "pending_review":
        raise ValueError("Fuente sin habilitación o revisión.")
    candidate: dict[str, object] = {}
    error: str | None = None
    try:
        candidate = adapter.extract(source)
    except ExtractError as failure:
        error = str(failure)
    except (OSError, UnicodeError, RuntimeError, ValueError):
        error = "invalid_or_unavailable_document"

    with engine.begin() as connection:
        save_source(connection, source, date.today())
        run_id: UUID = connection.execute(
            text("""
                INSERT INTO ingestion_runs (source_id, status, stats, error_summary)
                VALUES (:source, :status, CAST(:stats AS jsonb), :error) RETURNING id
            """),
            {
                "source": source.id,
                "status": "failed" if error else "success",
                "stats": json.dumps({"observed": int(not error)}),
                "error": error,
            },
        ).scalar_one()
        if error:
            return error, False
        payload = json.dumps(candidate, ensure_ascii=False, sort_keys=True)
        change = connection.execute(
            text("""
                INSERT INTO ingestion_candidates (
                    run_id, source_id, fingerprint, payload, reason
                )
                VALUES (:run_id, :source, :fingerprint, CAST(:payload AS jsonb),
                        'requires_catalog_review')
                ON CONFLICT (source_id, fingerprint) DO NOTHING
                RETURNING id
            """),
            {
                "run_id": run_id,
                "source": source.id,
                "fingerprint": hashlib.sha256(payload.encode()).hexdigest(),
                "payload": payload,
            },
        ).scalar_one_or_none()
        connection.execute(
            text("UPDATE sources SET last_success_at = now() WHERE id = :source"),
            {"source": source.id},
        )
    return "success", change is not None


def run_sources(
    engine: Engine, sources: list[Source], adapters: dict[str, SourceAdapter]
) -> bool:
    successful = True
    arxiv_requested = False
    for source in sources:
        if not source.enabled:
            continue
        if source.adapter == "arxiv":
            if arxiv_requested:
                sleep(3)
            arxiv_requested = True
        status, staged = stage_source(engine, source, adapters[source.adapter])
        print(f"{source.id}: {status}, candidatos nuevos={int(staged)}")
        successful = status == "success" and successful
    return successful


def approve_candidate(
    engine: Engine, candidate_id: UUID, slug: str, seeds: Path
) -> None:
    sources, manifest = load_seed_files(seeds)
    model = next((entry for entry in manifest.models if entry.slug == slug), None)
    if model is None:
        raise ValueError("La publicación requiere una ficha curada en el manifiesto.")
    with engine.begin() as connection:
        # The reviewer binds the provider candidate to an independently curated profile.
        candidate = connection.execute(
            text("""
                SELECT source_id, review_status FROM ingestion_candidates
                WHERE id = :id FOR UPDATE
            """),
            {"id": candidate_id},
        ).one_or_none()
        if candidate is None or candidate.review_status != "pending":
            raise ValueError("Candidato inexistente o resuelto.")
        for source in sources.sources:
            if source.id in (model.event.source_id, model.license_source_id):
                save_source(connection, source, manifest.reviewed_on)
        save_model(connection, model, manifest.reviewed_on)
        connection.execute(
            text("""
                UPDATE ingestion_candidates
                SET review_status = 'approved', reviewed_at = now()
                WHERE id = :id
            """),
            {"id": candidate_id},
        )


def discover_huggingface(client: httpx.Client, organization: str, limit: int) -> None:
    if not organization.isascii() or not organization.replace("-", "").isalnum():
        raise ValueError("Identificador de organización inválido.")
    from app.ingestion.http import fetch
    from app.ingestion.parsers import read_json

    url = f"https://huggingface.co/api/models?author={organization}&limit={limit}"
    data = read_json(fetch(client, url))
    if not isinstance(data, list):
        raise ExtractError("unexpected_provider_schema")
    for model in data:
        if isinstance(model, dict) and isinstance(model.get("id"), str):
            print(json.dumps({"repo_id": model["id"]}, ensure_ascii=False))
