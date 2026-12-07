"""Track source runs and reviewable candidates."""

from alembic import op

revision = "0002_ingestion"
down_revision = "0001_catalog"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
        CREATE TABLE ingestion_runs (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            source_id text NOT NULL REFERENCES sources(id),
            started_at timestamptz NOT NULL DEFAULT now(),
            finished_at timestamptz NOT NULL DEFAULT now(),
            status text NOT NULL CHECK (status IN ('success', 'failed')),
            stats jsonb NOT NULL DEFAULT '{}',
            error_summary text
        )
    """)
    op.execute("""
        CREATE TABLE ingestion_candidates (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            run_id uuid NOT NULL REFERENCES ingestion_runs(id),
            source_id text NOT NULL REFERENCES sources(id),
            fingerprint char(64) NOT NULL,
            payload jsonb NOT NULL,
            reason text NOT NULL,
            review_status text NOT NULL DEFAULT 'pending'
                CHECK (review_status IN ('pending', 'approved', 'rejected')),
            reviewed_at timestamptz,
            UNIQUE (source_id, fingerprint)
        )
    """)


def downgrade() -> None:
    op.execute("DROP TABLE ingestion_candidates, ingestion_runs")
