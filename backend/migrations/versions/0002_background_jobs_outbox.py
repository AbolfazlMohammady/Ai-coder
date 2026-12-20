"""Add PostgreSQL-owned background jobs and transactional outbox."""
from alembic import op
import sqlalchemy as sa

revision = "0002_background_jobs_outbox"
down_revision = "0001_durable_agent_runs"
branch_labels = None
depends_on = None

def upgrade() -> None:
    op.create_table("background_jobs",
        sa.Column("id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column("task_name", sa.String(120), nullable=False),
        sa.Column("status", sa.String(24), nullable=False, server_default="queued"),
        sa.Column("payload", sa.JSON(), nullable=False),
        sa.Column("payload_digest", sa.String(64), nullable=False),
        sa.Column("idempotency_key", sa.String(128), nullable=False),
        sa.Column("attempts", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("max_attempts", sa.Integer(), nullable=False, server_default="4"),
        sa.Column("available_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("deadline_at", sa.DateTime(timezone=True)),
        sa.Column("started_at", sa.DateTime(timezone=True)),
        sa.Column("completed_at", sa.DateTime(timezone=True)),
        sa.Column("result", sa.JSON()),
        sa.Column("error_code", sa.String(80)),
        sa.Column("error_message", sa.String(500)),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("task_name", "idempotency_key", name="uq_background_jobs_task_idempotency"))
    op.create_index("ix_background_jobs_status_available", "background_jobs", ["status", "available_at"])
    op.create_index("ix_background_jobs_created", "background_jobs", ["created_at"])
    op.create_table("outbox_messages",
        sa.Column("id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column("job_id", sa.Uuid(), nullable=False),
        sa.Column("available_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("locked_until", sa.DateTime(timezone=True)),
        sa.Column("attempts", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("published_at", sa.DateTime(timezone=True)),
        sa.Column("last_error_code", sa.String(80)),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["job_id"], ["background_jobs.id"], ondelete="CASCADE"),
        sa.UniqueConstraint("job_id", name="uq_outbox_messages_job"))
    op.create_index("ix_outbox_messages_dispatch", "outbox_messages", ["published_at", "available_at", "locked_until"])

def downgrade() -> None:
    op.drop_index("ix_outbox_messages_dispatch", table_name="outbox_messages")
    op.drop_table("outbox_messages")
    op.drop_index("ix_background_jobs_created", table_name="background_jobs")
    op.drop_index("ix_background_jobs_status_available", table_name="background_jobs")
    op.drop_table("background_jobs")
