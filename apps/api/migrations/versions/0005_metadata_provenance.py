"""Preserve Hub registration and pinned review revisions."""

from alembic import op

revision = "0005_metadata_provenance"
down_revision = "0004_chat_quota"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("ALTER TABLE sources ADD COLUMN revision varchar(40)")
    op.execute("ALTER TABLE models DROP CONSTRAINT models_release_status_check")
    op.execute("""
        ALTER TABLE models ADD CONSTRAINT models_release_status_check
        CHECK (release_status IN (
            'announced', 'published', 'released', 'hub_registered'
        ))
    """)


def downgrade() -> None:
    op.execute("ALTER TABLE models DROP CONSTRAINT models_release_status_check")
    op.execute("""
        UPDATE models SET release_status = 'published'
        WHERE release_status = 'hub_registered'
    """)
    op.execute("""
        ALTER TABLE models ADD CONSTRAINT models_release_status_check
        CHECK (release_status IN ('announced', 'published', 'released'))
    """)
    op.execute("ALTER TABLE sources DROP COLUMN revision")
