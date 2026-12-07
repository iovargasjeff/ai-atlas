import re
from dataclasses import dataclass
from datetime import date
from os import getenv
from threading import BoundedSemaphore
from typing import Literal

import httpx
from sqlalchemy import text
from sqlalchemy.engine import Connection, Engine

from app.catalog import queries
from app.comparisons.router import observations
from app.core.api import ApiError
from app.knowledge.encoder import BgeEncoder
from app.knowledge.service import retrieve
from app.rag.provider import GeminiProvider, LLMProvider, gemini_configured
from app.rag.schemas import ChatRequest, ChatResponse, Citation

_encoder = BgeEncoder()
_slots = BoundedSemaphore(2)


@dataclass(frozen=True)
class Fact:
    title: str
    content: str
    url: str
    locator: str
    event_date: date | None = None


def _mentions(connection: Connection, question: str) -> tuple[list[str], bool]:
    spans: dict[tuple[int, int], set[str]] = {}
    for row in queries.alias_rows(connection):
        for match in re.finditer(
            rf"(?<![\w./-]){re.escape(row.label)}(?![\w/-])", question, re.IGNORECASE
        ):
            spans.setdefault(match.span(), set()).add(row.slug)
    occupied: set[int] = set()
    slugs: set[str] = set()
    for (start, end), candidates in sorted(
        spans.items(), key=lambda item: (item[0][0] - item[0][1], item[0][0])
    ):
        span = set(range(start, end))
        if span & occupied:
            continue
        if len(candidates) != 1:
            return [], True
        occupied.update(span)
        slugs.update(candidates)
    return sorted(slugs), False


def _intent(question: str) -> str:
    rules = {
        "prices": r"\b(precio|precios|costo|costos|cuesta|price|pricing|cost|costs)\b",
        "benchmarks": r"\b(benchmark|benchmarks|puntaje|score|mmlu|gpqa)\b",
        "license_id": r"\b(licencia\w*|licen[cs]e\w*|comercial|commercial)\b",
        "hub_event": (
            r"\b(registr\w*|repository was created|creaci[oó]n del repositorio)\b"
        ),
        "event": r"\b(cu[aá]ndo|when|fecha|date|año|year|se lanz[oó]|se present[oó])\b",
    }
    return next(
        (intent for intent, rule in rules.items() if re.search(rule, question, re.I)),
        "summary",
    )


def _event_display(event_date: date, precision: str) -> str:
    size = {"day": 10, "month": 7, "year": 4}[precision]
    return event_date.isoformat()[:size]


def _structured(
    connection: Connection, slugs: list[str], intent: str, body: ChatRequest
) -> list[Fact]:
    facts: list[Fact] = []
    if intent in {"prices", "benchmarks"}:
        for item in observations(connection, slugs, intent, body.as_of)[:6]:
            facts.append(
                Fact(
                    item["slug"],
                    " · ".join(
                        str(item[key])
                        for key in (
                            "metric",
                            "evaluator",
                            "version",
                            "value",
                            "currency",
                            "unit",
                            "conditions",
                            "observed_at",
                        )
                        if item[key] is not None
                    ),
                    item["source_url"],
                    "Observación del proveedor",
                    item["observed_at"].date(),
                )
            )
        return facts
    for slug in slugs:
        model = queries.profile(connection, slug)
        if model is None or (
            body.filters.modalities
            and not set(model.outputs).intersection(body.filters.modalities)
        ):
            continue
        events = queries.timeline(connection, slug=slug, as_of=body.as_of, limit=4)
        if intent in {"event", "hub_event"}:
            for event in events:
                if (event.event_type == "hub_registered") != (intent == "hub_event"):
                    continue
                event_date = _event_display(event.event_date, event.date_precision)
                labels = {
                    "announced": ("anuncio", "announcement"),
                    "published": ("publicación", "publication"),
                    "released": ("lanzamiento", "release"),
                    "hub_registered": (
                        "registro del repositorio",
                        "repository registration",
                    ),
                }
                label = labels.get(
                    event.event_type, (event.event_type, event.event_type)
                )
                facts.append(
                    Fact(
                        model.name,
                        f"{model.name} · {label[body.language == 'en']} · {event_date}",
                        event.source_url,
                        "Evento histórico",
                        event.event_date if event.date_precision == "day" else None,
                    )
                )
        else:
            for row in queries.model_facts(connection, slug, body.as_of):
                if row.field == intent:
                    content = str(row.value)
                    if intent == "license_id":
                        content = f"{model.name} · {content}"
                    facts.append(
                        Fact(
                            model.name,
                            content,
                            row.source_url,
                            row.locator or "Ficha revisada",
                        )
                    )
    return facts


def _conceptual(engine: Engine, body: ChatRequest, slugs: list[str]) -> list[Fact]:
    # Require at least one meaningful lexical match before using semantic ranking.
    # This prevents nearest-neighbor matches to an unrelated question.
    terms = list(dict.fromkeys(re.findall(r"[^\W\d_]{6,}", body.question.casefold())))
    stopwords = {
        "puedes",
        "explícame",
        "explica",
        "diferencia",
        "modelos",
        "modelo",
        "cuáles",
        "consulta",
        "resume",
        "conoces",
        "existe",
        "please",
        "compare",
        "between",
    }
    terms = [word for word in terms if word not in stopwords][:10]
    if not terms:
        return []
    with engine.connect() as connection:
        rows = (
            connection.execute(
                text("""
            WITH q AS (
                SELECT websearch_to_tsquery('simple', :question) AS terms
            ), evidence AS (
                SELECT c.id::text AS id, c.title, c.content, c.locator, c.fts,
                       d.published_at, dm.model_id, d.source_id
                FROM chunks c JOIN documents d ON d.id = c.document_id
                JOIN document_models dm ON dm.document_id = d.id
                WHERE d.state = 'published'
                UNION ALL
                SELECT 'fact:' || f.id::text, model.name, f.value #>> '{}',
                       jsonb_build_object('section', 'Resumen de la ficha curada'),
                       to_tsvector('simple', model.name || ' ' || (f.value #>> '{}')),
                       (SELECT min(e.event_date) FROM model_events e
                        WHERE e.model_id = model.id AND e.source_id = f.source_id),
                       model.id, f.source_id
                FROM model_facts f JOIN models model ON model.id = f.model_id
                WHERE f.field = 'summary' AND f.review_status = 'approved'
                  AND NOT EXISTS (
                      SELECT 1 FROM document_models dm
                      JOIN documents d ON d.id = dm.document_id
                      WHERE dm.model_id = f.model_id AND d.source_id = f.source_id
                  )
            )
            SELECT DISTINCT c.id, c.title, c.content, c.locator, s.canonical_url,
                   ts_rank_cd(c.fts, q.terms) AS rank
            FROM evidence c
            JOIN sources s ON s.id = c.source_id
            JOIN models m ON m.id = c.model_id
            CROSS JOIN q
            WHERE m.reviewed_at IS NOT NULL
              AND s.policy IN ('summary_only', 'full_text_allowed') AND c.fts @@ q.terms
              AND (NOT :use_slugs OR m.slug = ANY(:slugs))
              AND (CAST(:as_of AS date) IS NULL OR c.published_at <= :as_of)
              AND (NOT :use_modalities OR EXISTS (
                  SELECT 1 FROM model_modalities mm WHERE mm.model_id = m.id
                      AND mm.direction = 'output' AND mm.modality = ANY(:modalities)))
            ORDER BY rank DESC, c.title, c.id LIMIT 8
        """),
                {
                    "question": " OR ".join(terms),
                    "as_of": body.as_of,
                    "slugs": slugs,
                    "use_slugs": bool(slugs),
                    "modalities": body.filters.modalities,
                    "use_modalities": bool(body.filters.modalities),
                },
            )
            .mappings()
            .all()
        )
    safe_ids = {row.id for row in rows}
    if not safe_ids:
        return []
    if not slugs and len(terms) >= 2:
        # Avoid answering a request about an unnamed model using one generic word.
        rows = [
            row
            for row in rows
            if sum(word in f"{row.title} {row.content}".casefold() for word in terms)
            >= 2
        ]
        safe_ids = {row.id for row in rows}
    if safe_ids and getenv("ATLAS_SEMANTIC_ENABLED") == "1":
        modality = (
            body.filters.modalities[0] if len(body.filters.modalities) == 1 else None
        )
        hits = retrieve(
            engine,
            _encoder,
            body.question,
            modality=modality,
            as_of=body.as_of,
            slug=slugs[0] if len(slugs) == 1 else None,
        )
        rank = {
            str(hit.id): index
            for index, hit in enumerate(hits)
            if str(hit.id) in safe_ids
        }
        rows = sorted(rows, key=lambda row: rank.get(row.id, 100))
    return [
        Fact(
            row.title,
            row.content,
            row.canonical_url,
            row.locator.get("section", "Fragmento revisado"),
        )
        for row in rows[:4]
    ]


def _choose(provider: LLMProvider, question: str, facts: dict[str, Fact]) -> list[str]:
    selections = provider.select(
        question, {key: value.content for key, value in facts.items()}
    )
    if any(key not in facts for key in selections):
        return []
    return list(dict.fromkeys(selections))


def answer(
    engine: Engine, body: ChatRequest, provider: LLMProvider | None = None
) -> ChatResponse:
    with engine.connect() as connection:
        snapshot = queries.snapshot_date(connection)
        names, ambiguous = _mentions(connection, body.question)
        explicit = set(body.filters.model_slugs)
        conflict = bool(explicit and names and not set(names).issubset(explicit))
        slugs = sorted(explicit or names)
        intent = _intent(body.question)
        facts = (
            []
            if ambiguous or conflict
            else _structured(connection, slugs, intent, body)
        )

    if intent == "summary" and not (ambiguous or conflict) and not facts:
        facts = _conceptual(engine, body, slugs)

    sources = {f"S{index}": fact for index, fact in enumerate(facts[:8], 1)}
    mode: Literal["gemini", "extractive"] = "gemini" if provider else "extractive"
    provider_notice: Literal["provider_unavailable"] | None = None
    if not sources:
        ids: list[str] = []
    elif provider:
        ids = _choose(provider, body.question, sources)
    else:
        ids = list(sources)[:6]
        try:
            config = gemini_configured()
            if config is not None:
                with httpx.Client(trust_env=False) as client:
                    ids = _choose(
                        GeminiProvider(client, *config), body.question, sources
                    )
                mode = "gemini"
        except ApiError as error:
            if error.code not in {"provider_unavailable", "provider_not_configured"}:
                raise
            provider_notice = "provider_unavailable"

    if not ids:
        if ambiguous or conflict:
            message = (
                "Indica qué variante quieres consultar."
                if body.language == "es"
                else "Specify the model variant."
            )
            missing = ["model_identity"]
        else:
            message = (
                "No hay evidencia suficiente en el catálogo para responder."
                if body.language == "es"
                else "There is not enough catalog evidence to answer."
            )
            missing = [intent]
        return ChatResponse(
            answer=message,
            status="insufficient_evidence",
            missing_data=missing,
            data_as_of=snapshot,
            mode=mode,
            provider_notice=provider_notice,
        )

    missing = []
    if len(slugs) > 1 and len(
        {fact.title for fact in (sources[key] for key in ids)}
    ) < len(slugs):
        missing.append("incomplete_model_coverage")
    return ChatResponse(
        answer="\n".join(f"{sources[key].content} [{key}]" for key in ids),
        citations=[
            Citation(
                id=key,
                title=sources[key].title,
                url=sources[key].url,
                locator=sources[key].locator,
                published_at=sources[key].event_date,
            )
            for key in ids
        ],
        status="partial" if missing else "answered",
        missing_data=missing,
        data_as_of=snapshot,
        mode=mode,
        provider_notice=provider_notice,
    )


def bounded_answer(engine: Engine, body: ChatRequest) -> ChatResponse:
    if not _slots.acquire(blocking=False):
        raise ApiError(
            429, "chat_busy", "El asistente está ocupado. Intenta nuevamente."
        )
    try:
        return answer(engine, body)
    finally:
        _slots.release()
