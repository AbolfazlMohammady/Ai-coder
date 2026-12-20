"""Add transient extracted-text staging for durable Knowledge jobs."""
from alembic import op
import sqlalchemy as sa

revision = "0003_knowledge_ingestion_staging"
down_revision = "0002_background_jobs_outbox"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("knowledge_sources", sa.Column("pending_text", sa.Text(), nullable=True))
    op.add_column("knowledge_sources", sa.Column("pending_content", sa.LargeBinary(), nullable=True))


def downgrade() -> None:
    op.drop_column("knowledge_sources", "pending_content")
    op.drop_column("knowledge_sources", "pending_text")
