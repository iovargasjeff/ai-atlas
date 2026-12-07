"""Create the relational catalog."""

from alembic import op

revision = "0001_catalog"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")
    op.execute("""
        CREATE TABLE organizations (
            id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
            slug text NOT NULL UNIQUE, name text NOT NULL, official_url text
        )
    """)
    op.execute("""
        CREATE TABLE model_families (
            id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
            organization_id bigint NOT NULL REFERENCES organizations(id),
            slug text NOT NULL, name text NOT NULL, UNIQUE (organization_id, slug)
        )
    """)
    op.execute("""
        CREATE TABLE models (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            family_id bigint NOT NULL REFERENCES model_families(id),
            slug text NOT NULL UNIQUE, name text NOT NULL,
            version text NOT NULL, variant text,
            base_model_id uuid REFERENCES models(id), reviewed_at timestamptz,
            release_status text NOT NULL
                CHECK (release_status IN ('announced', 'published', 'released')),
            UNIQUE NULLS NOT DISTINCT (family_id, version, variant),
            CHECK (base_model_id IS NULL OR base_model_id <> id)
        )
    """)
    op.execute("""
        CREATE TABLE sources (
            id text PRIMARY KEY, publisher text NOT NULL,
            canonical_url text NOT NULL UNIQUE,
            kind text NOT NULL, authority text NOT NULL
                CHECK (authority IN ('primary', 'secondary')),
            policy text NOT NULL CHECK (policy IN (
                'pending_review', 'metadata_only', 'summary_only', 'full_text_allowed'
            )), policy_reviewed_at date, last_success_at timestamptz
        )
    """)
    op.execute("""
        CREATE TABLE model_aliases (
            id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
            model_id uuid NOT NULL REFERENCES models(id),
            namespace text NOT NULL, alias text NOT NULL, UNIQUE (namespace, alias)
        )
    """)
    op.execute("""
        CREATE TABLE model_modalities (
            model_id uuid NOT NULL REFERENCES models(id),
            direction text NOT NULL CHECK (direction IN ('input', 'output')),
            modality text NOT NULL CHECK (modality IN ('text', 'image', 'video')),
            PRIMARY KEY (model_id, direction, modality)
        )
    """)
    op.execute("""
        CREATE TABLE model_events (
            id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
            model_id uuid NOT NULL REFERENCES models(id),
            event_type text NOT NULL,
            event_date date NOT NULL,
            date_precision text NOT NULL
                CHECK (date_precision IN ('day', 'month', 'year')),
            source_id text NOT NULL REFERENCES sources(id),
            observed_at timestamptz NOT NULL DEFAULT now(),
            UNIQUE (model_id, event_type, event_date, date_precision, source_id)
        )
    """)
    op.execute("""
        CREATE TABLE model_facts (
            id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
            model_id uuid NOT NULL REFERENCES models(id),
            field text NOT NULL, value jsonb NOT NULL, unit text,
            source_id text NOT NULL REFERENCES sources(id),
            observed_at timestamptz NOT NULL DEFAULT now(),
            valid_from date, review_status text NOT NULL
                CHECK (review_status IN ('pending', 'approved', 'rejected')),
            locator text,
            UNIQUE NULLS NOT DISTINCT (
                model_id, field, value, unit, source_id, valid_from
            )
        )
    """)
    op.execute("""
        CREATE TABLE offers (
            id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
            model_id uuid NOT NULL REFERENCES models(id),
            provider text NOT NULL, provider_model_id text NOT NULL, availability text,
            UNIQUE (provider, provider_model_id)
        )
    """)
    op.execute("""
        CREATE TABLE price_observations (
            id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
            offer_id bigint NOT NULL REFERENCES offers(id),
            metric text NOT NULL, amount numeric NOT NULL CHECK (amount >= 0),
            currency text NOT NULL, unit text NOT NULL,
            conditions jsonb NOT NULL DEFAULT '{}', observed_at timestamptz NOT NULL,
            source_id text NOT NULL REFERENCES sources(id),
            UNIQUE (
                offer_id, metric, currency, unit, conditions, observed_at, source_id
            )
        )
    """)
    op.execute("""
        CREATE TABLE benchmark_observations (
            id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
            model_id uuid NOT NULL REFERENCES models(id),
            evaluator text NOT NULL, benchmark text NOT NULL, benchmark_version text,
            score numeric NOT NULL, unit text NOT NULL,
            conditions jsonb NOT NULL DEFAULT '{}', observed_at timestamptz NOT NULL,
            source_id text NOT NULL REFERENCES sources(id),
            UNIQUE NULLS NOT DISTINCT (
                model_id, evaluator, benchmark, benchmark_version, unit,
                conditions, observed_at, source_id
            )
        )
    """)
    op.execute(
        "CREATE INDEX price_history_idx "
        "ON price_observations(offer_id, metric, observed_at DESC)"
    )


def downgrade() -> None:
    op.execute("""
        DROP TABLE benchmark_observations,
            price_observations,
            offers,
            model_facts,
            model_events,
            model_modalities,
            model_aliases,
            sources,
            models,
            model_families,
            organizations
    """)
