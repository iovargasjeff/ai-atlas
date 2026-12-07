import hashlib
import json
from dataclasses import dataclass
from datetime import date
from typing import Literal
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.engine import Engine

from app.catalog.schemas import Modality
from app.knowledge.encoder import Encoder, validate_vector

CHUNK_TOKENS = 450
OVERLAP = 70
CHUNK_VERSION = "tokens450-overlap70-v1"


@dataclass(frozen=True)
class Section:
    title: str
    content: str
    locator: str = "Resumen de la ficha curada"


@dataclass(frozen=True)
class Chunk:
    content: str
    token_count: int


@dataclass(frozen=True)
class Evidence:
    id: UUID
    title: str
    content: str
    locator: dict[str, str]
    source_url: str
    score: float


def split_section(section: Section, encoder: Encoder) -> list[Chunk]:
    tokens = encoder.tokenize(section.content)
    if len(tokens) <= CHUNK_TOKENS:
        return [Chunk(section.content, len(tokens))] if tokens else []
    chunks = []
    for start in range(0, len(tokens), CHUNK_TOKENS - OVERLAP):
        window = tokens[start : start + CHUNK_TOKENS]
        chunks.append(Chunk(encoder.decode(window), len(window)))
        if start + CHUNK_TOKENS >= len(tokens):
            break
    return chunks


def reindex_catalog(engine: Engine, encoder: Encoder, *, pending_only: bool) -> int:
    with engine.connect() as connection:
        profiles = (
            connection.execute(
                text("""
            SELECT DISTINCT ON (m.id, s.id)
                m.id AS model_id, m.name, s.id AS source_id, s.canonical_url,
                f.value #>> '{}' AS summary, e.event_date AS published_at
            FROM model_facts f
            JOIN models m ON m.id = f.model_id
            JOIN sources s ON s.id = f.source_id
            JOIN model_events e ON e.model_id = m.id AND e.source_id = s.id
            WHERE f.field = 'summary' AND f.review_status = 'approved'
              AND m.reviewed_at IS NOT NULL
              AND s.policy IN ('summary_only', 'full_text_allowed')
            ORDER BY m.id, s.id, f.observed_at DESC, f.id DESC, e.event_date
        """)
            )
            .mappings()
            .all()
        )
        existing = set(
            connection.execute(
                text("""
            SELECT revision FROM documents WHERE state IN ('published', 'rejected')
        """)
            ).scalars()
        )

    sections = []
    for profile in profiles:
        section = Section(profile["name"], profile["summary"])
        digest = hashlib.sha256(section.content.encode()).hexdigest()
        revision = hashlib.sha256(
            json.dumps(
                [
                    str(profile["model_id"]),
                    profile["source_id"],
                    section.title,
                    digest,
                    encoder.version,
                    CHUNK_VERSION,
                ]
            ).encode()
        ).hexdigest()
        if pending_only and revision in existing:
            continue
        chunks = split_section(section, encoder)
        if chunks:
            sections.append((profile, section, digest, revision, chunks))
    if not sections:
        return 0
    vectors = iter(
        encoder.embed(
            [
                f"{section.title}\n{chunk.content}"
                for _, section, _, _, chunks in sections
                for chunk in chunks
            ]
        )
    )

    published = 0
    with engine.begin() as connection:
        # Serialize index publication. Encoding happens before the write transaction.
        connection.execute(text("SELECT pg_advisory_xact_lock(238032178)"))
        for profile, section, digest, revision, chunks in sections:
            chunk_vectors = [next(vectors) for _ in chunks]
            for vector in chunk_vectors:
                validate_vector(vector)
            document_id = connection.execute(
                text("""
                    INSERT INTO documents(
                        source_id, revision, content_hash, title, published_at, state
                    )
                    VALUES (:source_id, :revision, :hash, :title, :published_at,
                            'indexed')
                    ON CONFLICT (source_id, revision)
                    DO UPDATE SET title = EXCLUDED.title
                    WHERE documents.state <> 'rejected'
                    RETURNING id
                """),
                {
                    **profile,
                    "title": section.title,
                    "hash": digest,
                    "revision": revision,
                },
            ).scalar_one_or_none()
            if document_id is None:
                continue
            connection.execute(
                text("""
                    INSERT INTO document_models(document_id, model_id)
                    VALUES (:document_id, :model_id) ON CONFLICT DO NOTHING
                """),
                {"document_id": document_id, "model_id": profile["model_id"]},
            )
            connection.execute(
                text("""
                    INSERT INTO chunks(document_id, ordinal, title, content, locator,
                                       token_count, embedding, embedding_version)
                    VALUES (:document_id, :ordinal, :title, :content,
                            CAST(:locator AS jsonb), :token_count,
                            CAST(:vector AS vector), :version)
                    ON CONFLICT (document_id, ordinal) DO NOTHING
                """),
                [
                    {
                        "document_id": document_id,
                        "ordinal": ordinal,
                        "title": section.title,
                        "content": chunk.content,
                        "locator": json.dumps({"section": section.locator}),
                        "token_count": chunk.token_count,
                        "vector": json.dumps(vector),
                        "version": encoder.version,
                    }
                    for ordinal, (chunk, vector) in enumerate(
                        zip(chunks, chunk_vectors, strict=True)
                    )
                ],
            )
            connection.execute(
                text("""
                    UPDATE documents d SET state = 'indexed'
                    FROM document_models dm
                    WHERE dm.document_id = d.id AND dm.model_id = :model_id
                      AND d.source_id = :source_id AND d.state = 'published'
                      AND d.id <> :document_id
                """),
                {
                    "model_id": profile["model_id"],
                    "source_id": profile["source_id"],
                    "document_id": document_id,
                },
            )
            connection.execute(
                text("UPDATE documents SET state = 'published' WHERE id = :id"),
                {"id": document_id},
            )
            published += 1
    return published


_FILTERED_CHUNKS = """
    SELECT DISTINCT c.id, c.title, c.content, c.locator, s.canonical_url,
           c.fts, c.embedding
    FROM chunks c
    JOIN documents d ON d.id = c.document_id
    JOIN sources s ON s.id = d.source_id
    JOIN document_models dm ON dm.document_id = d.id
    JOIN models m ON m.id = dm.model_id
    WHERE d.state = 'published' AND m.reviewed_at IS NOT NULL
      AND s.policy IN ('summary_only', 'full_text_allowed')
      AND c.embedding_version = :version
      AND (CAST(:slug AS text) IS NULL OR m.slug = :slug)
      AND (CAST(:as_of AS date) IS NULL OR d.published_at <= :as_of)
      AND (CAST(:modality AS text) IS NULL OR EXISTS (
          SELECT 1 FROM model_modalities mm
          WHERE mm.model_id = m.id AND mm.direction = 'output'
            AND mm.modality = :modality
      ))
"""


def retrieve(
    engine: Engine,
    encoder: Encoder,
    question: str,
    *,
    modality: Modality | None = None,
    slug: str | None = None,
    as_of: date | None = None,
    top_k: int = 8,
    strategy: Literal["hybrid", "vector"] = "hybrid",
) -> list[Evidence]:
    question = question.strip()
    if not question:
        return []
    (vector,) = encoder.embed([question])
    validate_vector(vector)
    args = {
        "query": question,
        "vector": json.dumps(vector),
        "version": encoder.version,
        "modality": modality,
        "slug": slug,
        "as_of": as_of,
    }
    with engine.connect() as connection:
        lexical = (
            ()
            if strategy == "vector"
            else (
                connection.execute(
                    text(f"""
                WITH filtered AS ({_FILTERED_CHUNKS}),
                     q AS (SELECT websearch_to_tsquery('simple', :query) AS terms)
                SELECT id, title, content, locator, canonical_url
                FROM filtered, q WHERE fts @@ terms
                ORDER BY ts_rank_cd(fts, terms) DESC, id LIMIT 20
            """),
                    args,
                )
                .mappings()
                .all()
            )
        )
        semantic = (
            connection.execute(
                text(f"""
                WITH filtered AS ({_FILTERED_CHUNKS})
                SELECT id, title, content, locator, canonical_url FROM filtered
                ORDER BY embedding <=> CAST(:vector AS vector), id LIMIT 20
            """),
                args,
            )
            .mappings()
            .all()
        )
    scores: dict[UUID, float] = {}
    evidence = {}
    for ranking in (lexical, semantic):
        for rank, row in enumerate(ranking, 1):
            scores[row.id] = scores.get(row.id, 0) + 1 / (60 + rank)
            evidence[row.id] = row
    limit = min(max(top_k, 0), 8)
    return [
        Evidence(
            row.id,
            row.title,
            row.content,
            row.locator,
            row.canonical_url,
            scores[row.id],
        )
        for key in sorted(scores, key=lambda item: (-scores[item], str(item)))[:limit]
        if (row := evidence[key]) is not None
    ]
