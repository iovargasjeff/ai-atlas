import argparse
import json
from dataclasses import asdict
from os import getenv
from pathlib import Path

from pydantic import Field, HttpUrl
from sqlalchemy.engine import Engine

from app.catalog.schemas import Modality
from app.core.db import get_engine
from app.knowledge.encoder import BgeEncoder, Encoder
from app.knowledge.service import reindex_catalog, retrieve
from app.sources.schemas import ManifestRecord


class EvaluationQuestion(ManifestRecord):
    id: str
    question: str
    modality: Modality
    gold_urls: list[HttpUrl] = Field(min_length=1)


def evaluate(engine: Engine, encoder: Encoder, questions: Path) -> dict[str, object]:
    cases = [
        EvaluationQuestion.model_validate_json(line)
        for line in questions.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    failures = []
    for case in cases:
        results = retrieve(engine, encoder, case.question, modality=case.modality)
        if not set(str(url) for url in case.gold_urls).intersection(
            result.source_url for result in results
        ):
            failures.append(case.id)
    return {
        "encoder": encoder.version,
        "hit": len(cases) - len(failures),
        "total": len(cases),
        "recall_at_8": (len(cases) - len(failures)) / len(cases) if cases else None,
        "missed": failures,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Índice de conocimiento de AI Atlas")
    subcommands = parser.add_subparsers(dest="command", required=True)
    reindex = subcommands.add_parser("reindex")
    reindex.add_argument("--pending", action="store_true")
    query = subcommands.add_parser("query")
    query.add_argument("question")
    query.add_argument("--modality", choices=["text", "image", "video"])
    query.add_argument("--slug")
    evaluation = subcommands.add_parser("evaluate")
    evaluation.add_argument(
        "--questions", type=Path, default=Path("../../data/eval/questions.jsonl")
    )
    args = parser.parse_args()

    database_url = None
    if args.command == "reindex":
        database_url = getenv("ETL_DATABASE_URL")
    database_url = database_url or getenv("DATABASE_URL")
    if not database_url:
        parser.error("Configura DATABASE_URL o ETL_DATABASE_URL para reindexar.")
    engine = get_engine(database_url)
    encoder = BgeEncoder()
    if args.command == "reindex":
        result: object = {
            "published": reindex_catalog(engine, encoder, pending_only=args.pending)
        }
    elif args.command == "query":
        result = [
            asdict(hit)
            for hit in retrieve(
                engine,
                encoder,
                args.question,
                modality=args.modality,
                slug=args.slug,
            )
        ]
    else:
        result = evaluate(engine, encoder, args.questions)
    print(json.dumps(result, ensure_ascii=False, default=str))


if __name__ == "__main__":
    main()
