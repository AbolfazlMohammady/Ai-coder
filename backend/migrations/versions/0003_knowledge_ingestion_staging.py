"""Ensure Knowledge tables exist and add transient ingestion staging columns.

The Knowledge tables predate Alembic in some local installations because they were
originally created by metadata startup. Create only missing tables so clean databases
work while existing Knowledge rows and schemas remain untouched.
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0003_knowledge_ingestion_staging"
down_revision = "0002_background_jobs_outbox"
branch_labels = None
depends_on = None


def _tables() -> set[str]:
    return set(sa.inspect(op.get_bind()).get_table_names())


def _columns(table_name: str) -> set[str]:
    return {column["name"] for column in sa.inspect(op.get_bind()).get_columns(table_name)}


def _indexes(table_name: str) -> set[str]:
    return {index["name"] for index in sa.inspect(op.get_bind()).get_indexes(table_name)}


def upgrade() -> None:
    tables = _tables()

    if "knowledge_sources" not in tables:
        op.create_table(
            "knowledge_sources",
            sa.Column("id", sa.Uuid(), primary_key=True, nullable=False),
            sa.Column("scope_type", sa.String(32), nullable=False),
            sa.Column("scope_id", sa.String(200), nullable=False),
            sa.Column("owner_user_id", sa.String(200)),
            sa.Column("filename", sa.String(512), nullable=False),
            sa.Column("media_type", sa.String(150), nullable=False),
            sa.Column("size_bytes", sa.Integer(), nullable=False),
            sa.Column("sha256", sa.String(64), nullable=False),
            sa.Column("source_uri", sa.Text()),
            sa.Column("parser_status", sa.String(24), nullable=False, server_default="pending"),
            sa.Column("parser_error", sa.Text()),
            sa.Column("pending_text", sa.Text()),
            sa.Column("pending_content", sa.LargeBinary()),
            sa.Column("source_metadata", postgresql.JSONB(), nullable=False, server_default=sa.text("'{}'")),
            sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
            sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        )
    else:
        columns = _columns("knowledge_sources")
        if "pending_text" not in columns:
            op.add_column("knowledge_sources", sa.Column("pending_text", sa.Text(), nullable=True))
        if "pending_content" not in columns:
            op.add_column("knowledge_sources", sa.Column("pending_content", sa.LargeBinary(), nullable=True))

    if "knowledge_chunks" not in tables:
        op.create_table(
            "knowledge_chunks",
            sa.Column("id", sa.Uuid(), primary_key=True, nullable=False),
            sa.Column("source_id", sa.Uuid(), nullable=False),
            sa.Column("scope_type", sa.String(32), nullable=False),
            sa.Column("scope_id", sa.String(200), nullable=False),
            sa.Column("chunk_index", sa.Integer(), nullable=False),
            sa.Column("content", sa.Text(), nullable=False),
            sa.Column("start_offset", sa.Integer(), nullable=False),
            sa.Column("end_offset", sa.Integer(), nullable=False),
            sa.Column("token_count", sa.Integer()),
            sa.Column("embedding_model", sa.String(200)),
            sa.Column("embedding_text_hash", sa.String(64)),
            sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        )

    if "memory_records" not in tables:
        op.create_table(
            "memory_records",
            sa.Column("id", sa.Uuid(), primary_key=True, nullable=False),
            sa.Column("scope_type", sa.String(32), nullable=False),
            sa.Column("scope_id", sa.String(200), nullable=False),
            sa.Column("owner_user_id", sa.String(200)),
            sa.Column("category", sa.String(40), nullable=False, server_default="fact"),
            sa.Column("title", sa.String(300), nullable=False),
            sa.Column("content", sa.Text(), nullable=False),
            sa.Column("source_refs", postgresql.JSONB(), nullable=False, server_default=sa.text("'[]'")),
            sa.Column("confidence", sa.Float(), nullable=False, server_default="1.0"),
            sa.Column("visibility", sa.String(24), nullable=False, server_default="private"),
            sa.Column("expires_at", sa.DateTime(timezone=True)),
            sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
            sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        )

    expected_indexes = {
        "knowledge_sources": [
            ("ix_knowledge_sources_scope", ["scope_type", "scope_id"], False),
            ("uq_knowledge_source_scope_hash", ["scope_type", "scope_id", "sha256"], True),
        ],
        "knowledge_chunks": [
            ("ix_knowledge_chunks_scope", ["scope_type", "scope_id"], False),
            ("ix_knowledge_chunks_source_scope", ["source_id", "scope_type", "scope_id"], False),
        ],
        "memory_records": [
            ("ix_memory_records_scope", ["scope_type", "scope_id"], False),
            ("ix_memory_records_expires_at", ["expires_at"], False),
        ],
    }
    for table_name, indexes in expected_indexes.items():
        existing = _indexes(table_name)
        for name, columns, unique in indexes:
            if name not in existing:
                op.create_index(name, table_name, columns, unique=unique)


def downgrade() -> None:
    # Knowledge tables may have existed before Alembic and may contain user data.
    # Remove only the staging columns introduced by this revision; never drop data.
    columns = _columns("knowledge_sources")
    if "pending_content" in columns:
        op.drop_column("knowledge_sources", "pending_content")
    if "pending_text" in columns:
        op.drop_column("knowledge_sources", "pending_text")
