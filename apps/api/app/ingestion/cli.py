import argparse
import json
from os import getenv
from pathlib import Path
from uuid import UUID

import httpx
import yaml
from sqlalchemy import text

from app.catalog.seed import SourceManifest
from app.core.db import get_engine
from app.ingestion.adapters import source_adapters
from app.ingestion.service import approve_candidate, discover_huggingface, run_sources


def main() -> int:
    parser = argparse.ArgumentParser(description="Ingesta administrativa de AI Atlas")
    subcommands = parser.add_subparsers(dest="command", required=True)
    run = subcommands.add_parser("run")
    run.add_argument(
        "--manifest", type=Path, default=Path("../../data/seeds/sources.yaml")
    )
    run.add_argument("--dry-run", action="store_true")
    run.add_argument("--raw-dir", type=Path, default=Path("../../data/raw"))
    review = subcommands.add_parser("review")
    review.add_argument("--list", action="store_true", required=True)
    approve = subcommands.add_parser("approve")
    approve.add_argument("--candidate-id", type=UUID, required=True)
    approve.add_argument("--model-slug", required=True)
    approve.add_argument("--seeds", type=Path, default=Path("../../data/seeds"))
    discover = subcommands.add_parser("discover")
    discover.add_argument("--source", choices=["huggingface"], required=True)
    discover.add_argument("--organization", required=True)
    discover.add_argument("--limit", type=int, choices=range(1, 101), default=30)
    args = parser.parse_args()

    if args.command == "discover":
        with httpx.Client(trust_env=False) as client:
            discover_huggingface(client, args.organization, args.limit)
        return 0

    manifest = None
    if args.command == "run":
        manifest = SourceManifest.model_validate(
            yaml.safe_load(args.manifest.read_text(encoding="utf-8"))
        )
        if args.dry_run:
            for source in manifest.sources:
                if source.enabled:
                    print(json.dumps({"source": source.id, "adapter": source.adapter}))
            return 0

    database_url = getenv("ETL_DATABASE_URL") or getenv("DATABASE_URL")
    if not database_url:
        parser.error("Configura ETL_DATABASE_URL o DATABASE_URL.")
    engine = get_engine(database_url)

    if manifest is not None:
        with httpx.Client(trust_env=False) as client:
            return int(
                not run_sources(
                    engine, manifest.sources, source_adapters(client, args.raw_dir)
                )
            )
    if args.command == "approve":
        approve_candidate(engine, args.candidate_id, args.model_slug, args.seeds)
    if args.command == "review":
        with engine.connect() as connection:
            for row in connection.execute(
                text("""
                SELECT id, source_id, reason FROM ingestion_candidates
                WHERE review_status = 'pending' ORDER BY source_id, id
            """)
            ).mappings():
                print(json.dumps(dict(row), default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
