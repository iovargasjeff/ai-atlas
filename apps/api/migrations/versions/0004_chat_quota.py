"""Keep request quotas across API restarts."""

from alembic import op

revision = "0004_chat_quota"
down_revision = "0003_knowledge"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
        CREATE TABLE chat_usage (
            day date NOT NULL,
            actor text NOT NULL,
            calls integer NOT NULL CHECK (calls > 0),
            PRIMARY KEY (day, actor)
        )
    """)


def downgrade() -> None:
    op.execute("DROP TABLE chat_usage")
