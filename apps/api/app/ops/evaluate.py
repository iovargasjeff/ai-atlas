"""Evaluate the seeded snapshot without dispatching a full suite to Gemini."""

import argparse
import json
import math
from datetime import date
from os import getenv
from pathlib import Path
from statistics import median
from time import perf_counter

import httpx
from pydantic import BaseModel
from sqlalchemy.engine import Engine

from app.catalog.schemas import Modality
from app.core.api import ApiError
from app.core.db import get_engine
from app.knowledge.encoder import BgeEncoder
from app.knowledge.service import retrieve
from app.rag.provider import GeminiProvider, gemini_configured
from app.rag.schemas import ChatRequest, ChatResponse, Filters
from app.rag.service import answer


class Case(BaseModel):
    id: str
    category: str
    question: str
    language: str
    modality: Modality | None
    gold_urls: list[str]
    facts: list[str]
    as_of: date | None


class CachedEncoder:
    def __init__(self, encoder: BgeEncoder, questions: list[str]) -> None:
        self.encoder = encoder
        self.version = encoder.version
        self.cache = dict(zip(questions, encoder.embed(questions), strict=True))

    def tokenize(self, value: str) -> list[int]:
        return self.encoder.tokenize(value)

    def decode(self, tokens: list[int]) -> str:
        return self.encoder.decode(tokens)

    def embed(self, texts: list[str]) -> list[list[float]]:
        return [self.cache[value] for value in texts]


class ExtractEvidence:
    def select(self, question: str, evidence: dict[str, str]) -> list[str]:
        return list(evidence)[:6]


def request_for(case: Case) -> ChatRequest:
    return ChatRequest(
        question=case.question,
        filters=Filters(modalities=[case.modality] if case.modality else []),
        language="en" if case.language == "en" else "es",
        as_of=case.as_of,
    )


def score(case: Case, response: ChatResponse) -> tuple[bool, int, int]:
    expected = set(case.gold_urls)
    citations = [citation.url for citation in response.citations]
    relevant = sum(url in expected for url in citations)
    correct = (
        response.status == "insufficient_evidence" and not citations
        if not expected
        else expected.issubset(citations)
        and all(fact.casefold() in response.answer.casefold() for fact in case.facts)
    )
    return correct, relevant, len(citations)


def measure_latency(values: list[float]) -> dict[str, float]:
    return {
        "p50": round(median(values), 3),
        "p95": round(sorted(values)[math.ceil(len(values) * 0.95) - 1], 3),
    }


def offline(engine: Engine, cases: list[Case]) -> dict[str, object]:
    eligible = [case for case in cases if case.gold_urls]
    encoder = CachedEncoder(BgeEncoder(), [case.question for case in eligible])
    results: dict[str, object] = {}
    for strategy in ("hybrid", "vector"):
        hits = 0
        misses = []
        for case in eligible:
            if strategy == "hybrid":
                evidence = retrieve(
                    engine, encoder, case.question, modality=case.modality
                )
            else:
                evidence = retrieve(
                    engine,
                    encoder,
                    case.question,
                    modality=case.modality,
                    strategy="vector",
                )
            if set(case.gold_urls).intersection(hit.source_url for hit in evidence):
                hits += 1
            else:
                misses.append(case.id)
        results[strategy] = {"hit": hits, "total": len(eligible), "misses": misses}

    by_category: dict[str, list[int]] = {}
    relevant = citations = 0
    elapsed = []
    misses = []
    local = ExtractEvidence()
    for case in cases:
        started = perf_counter()
        response = answer(engine, request_for(case), local)
        elapsed.append(perf_counter() - started)
        passed, correct_citations, total_citations = score(case, response)
        tally = by_category.setdefault(case.category, [0, 0])
        tally[0] += int(passed)
        tally[1] += 1
        relevant += correct_citations
        citations += total_citations
        if not passed:
            misses.append(case.id)
    return {
        "snapshot": encoder.version,
        "recall_at_8": results,
        "extractive_by_category_hit_total": by_category,
        "aligned_citations_hit_total": [relevant, citations],
        "extractive_elapsed_seconds": measure_latency(elapsed),
        "misses": misses,
    }


def live(engine: Engine, cases: list[Case]) -> dict[str, object]:
    config = gemini_configured()
    if config is None:
        return {"blocked": "missing_configuration"}
    key, model = config
    results = []
    for category in ("history", "comparison", "concept"):
        case = next(case for case in cases if case.category == category)
        usage: list[dict[str, object]] = []

        def record(
            response: httpx.Response, recorded: list[dict[str, object]] = usage
        ) -> None:
            response.read()
            raw = response.json()
            stats = raw.get("usageMetadata", {})
            recorded.append(
                {
                    "http": response.status_code,
                    **{
                        name: stats[name]
                        for name in (
                            "promptTokenCount",
                            "candidatesTokenCount",
                            "totalTokenCount",
                        )
                        if name in stats
                    },
                }
            )

        with httpx.Client(
            trust_env=False, timeout=20, event_hooks={"response": [record]}
        ) as client:
            case_result: dict[str, object] = {"id": case.id}
            started = perf_counter()
            try:
                response = answer(
                    engine, request_for(case), GeminiProvider(client, key, model)
                )
                case_result["rag_correct"] = score(case, response)[0]
            except ApiError as error:
                case_result["rag_error"] = error.code
            case_result["rag_seconds"] = round(perf_counter() - started, 3)
            if usage:
                case_result["rag_usage"] = usage[-1]
            if usage and usage[-1]["http"] in {403, 429, 503}:
                results.append(case_result)
                break
            started = perf_counter()
            try:
                raw = client.post(
                    f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
                    headers={"x-goog-api-key": key},
                    json={
                        "contents": [{"parts": [{"text": case.question}]}],
                        "generationConfig": {"temperature": 0, "maxOutputTokens": 512},
                    },
                )
                raw.raise_for_status()
                parts = raw.json()["candidates"][0]["content"]["parts"]
                baseline = " ".join(
                    part.get("text", "") for part in parts if not part.get("thought")
                )
                case_result["baseline_correct"] = all(
                    fact.casefold() in baseline.casefold() for fact in case.facts
                )
            except (httpx.HTTPError, KeyError, IndexError, ValueError):
                case_result["baseline_error"] = "provider_unavailable"
            case_result["baseline_seconds"] = round(perf_counter() - started, 3)
            if len(usage) > 1:
                case_result["baseline_usage"] = usage[-1]
            results.append(case_result)
    return {"model": model, "cases": results}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--live", action="store_true")
    parser.add_argument(
        "--cases", type=Path, default=Path("../../data/eval/phase7.jsonl")
    )
    args = parser.parse_args()
    cases = [
        Case.model_validate_json(line)
        for line in args.cases.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    if len(cases) != 40:
        parser.error("Se requieren 40 casos del conjunto ampliado.")
    url = getenv("DATABASE_URL")
    if not url:
        parser.error("Configura DATABASE_URL para el snapshot de evaluación.")
    engine = get_engine(url)
    result = live(engine, cases) if args.live else offline(engine, cases)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
