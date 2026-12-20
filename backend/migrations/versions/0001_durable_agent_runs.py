"""Create baseline tables and durable agent-run persistence.

Existing tables are left untouched when present: create_all(checkfirst=True) only creates
missing tables. This allows an existing local database to gain Alembic tracking and the
new runtime tables without dropping or rewriting existing user data.
"""
from alembic import op

revision = "0001_durable_agent_runs"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    from app.db import Base
    import app.models  # noqa: F401
    import app.agent_models  # noqa: F401
    import app.knowledge.models  # noqa: F401

    Base.metadata.create_all(bind=op.get_bind(), checkfirst=True)


def downgrade() -> None:
    # Only remove tables introduced by this migration. Existing conversation and
    # knowledge tables are intentionally retained to avoid accidental data loss.
    from app.agent_models import AgentRun, RunCheckpoint, RunEvent

    bind = op.get_bind()
    for model in (RunCheckpoint, RunEvent, AgentRun):
        model.__table__.drop(bind=bind, checkfirst=True)
