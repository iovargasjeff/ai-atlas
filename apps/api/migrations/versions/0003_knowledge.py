"""Add versioned documents and hybrid retrieval fields."""

from alembic import op

revision = "0003_knowledge"
down_revision = "0002_ingestion"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
        CREATE TABLE documents (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            source_id text NOT NULL REFERENCES sources(id),
            revision text NOT NULL,
            content_hash char(64) NOT NULL,
            title text NOT NULL,
            published_at date,
            retrieved_at timestamptz NOT NULL DEFAULT now(),
            state text NOT NULL
                CHECK (state IN ('pending', 'indexed', 'published', 'rejected')),
            storage_key text,
            UNIQUE (source_id, revision)
        )
    """)
    op.execute("""
        CREATE TABLE document_models (
            document_id uuid NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
            model_id uuid NOT NULL REFERENCES models(id),
            PRIMARY KEY (document_id, model_id)
        )
    """)
    op.execute("""
        CREATE TABLE chunks (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            document_id uuid NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
            ordinal integer NOT NULL CHECK (ordinal >= 0),
            title text NOT NULL,
            content text NOT NULL,
            locator jsonb NOT NULL,
            token_count integer NOT NULL CHECK (token_count > 0),
            embedding vector(1024) NOT NULL,
            embedding_version text NOT NULL,
            fts tsvector GENERATED ALWAYS AS (
                to_tsvector('simple', title || ' ' || content)
            ) STORED,
            UNIQUE (document_id, ordinal)
        )
    """)
    op.execute("CREATE INDEX chunks_fts_idx ON chunks USING gin (fts)")


def downgrade() -> None:
    op.execute("DROP TABLE chunks, document_models, documents")
