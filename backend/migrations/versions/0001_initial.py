"""initial schema: users, repos, code graph, chunks, memories, logs, tokens

Revision ID: 0001_initial
Revises:
Create Date: 2026-12-06
"""
from __future__ import annotations

import sqlalchemy as sa
from alembic import op
from pgvector.sqlalchemy import Vector
from sqlalchemy.dialects import postgresql as pg

from app.config import settings

revision = "0001_initial"
down_revision = None
branch_labels = None
depends_on = None

DIM = settings.embedding_dim
_uuid = sa.text("gen_random_uuid()")
_now = sa.text("now()")


def _id():
    return sa.Column("id", pg.UUID(as_uuid=True), primary_key=True, server_default=_uuid)


def _timestamps():
    return (
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=_now, nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=_now, nullable=False),
    )


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")

    op.create_table(
        "users",
        _id(),
        sa.Column("email", sa.String(320), nullable=False, unique=True),
        sa.Column("password_hash", sa.String(255), nullable=False),
        sa.Column("display_name", sa.String(120), nullable=True),
        sa.Column("is_active", sa.Boolean, nullable=False, server_default=sa.true()),
        *_timestamps(),
    )
    op.create_index("ix_users_email", "users", ["email"])

    op.create_table(
        "repositories",
        _id(),
        sa.Column("user_id", pg.UUID(as_uuid=True),
                  sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("remote_url", sa.String(1024), nullable=False),
        sa.Column("default_branch", sa.String(255), nullable=False, server_default="main"),
        sa.Column("status", sa.String(32), nullable=False, server_default="queued"),
        sa.Column("progress", sa.Integer, nullable=False, server_default="0"),
        sa.Column("status_detail", sa.String(255), nullable=True),
        sa.Column("error", sa.Text, nullable=True),
        sa.Column("last_indexed_sha", sa.String(64), nullable=True),
        sa.Column("file_count", sa.Integer, nullable=False, server_default="0"),
        sa.Column("symbol_count", sa.Integer, nullable=False, server_default="0"),
        sa.Column("chunk_count", sa.Integer, nullable=False, server_default="0"),
        *_timestamps(),
    )
    op.create_index("ix_repositories_user_id", "repositories", ["user_id"])
    op.create_index("ix_repositories_status", "repositories", ["status"])

    op.create_table(
        "files",
        _id(),
        sa.Column("repo_id", pg.UUID(as_uuid=True),
                  sa.ForeignKey("repositories.id", ondelete="CASCADE"), nullable=False),
        sa.Column("path", sa.String(1024), nullable=False),
        sa.Column("language", sa.String(32), nullable=False),
        sa.Column("blob_sha", sa.String(64), nullable=False),
        sa.Column("loc", sa.Integer, nullable=False, server_default="0"),
        *_timestamps(),
    )
    op.create_index("ix_files_repo_id", "files", ["repo_id"])
    op.create_index("ix_files_repo_path", "files", ["repo_id", "path"], unique=True)

    op.create_table(
        "symbols",
        _id(),
        sa.Column("repo_id", pg.UUID(as_uuid=True),
                  sa.ForeignKey("repositories.id", ondelete="CASCADE"), nullable=False),
        sa.Column("file_id", pg.UUID(as_uuid=True),
                  sa.ForeignKey("files.id", ondelete="CASCADE"), nullable=False),
        sa.Column("kind", sa.String(32), nullable=False),
        sa.Column("name", sa.String(512), nullable=False),
        sa.Column("qualified_name", sa.String(1024), nullable=False),
        sa.Column("signature", sa.Text, nullable=True),
        sa.Column("docstring", sa.Text, nullable=True),
        sa.Column("start_line", sa.Integer, nullable=False),
        sa.Column("end_line", sa.Integer, nullable=False),
        *_timestamps(),
    )
    op.create_index("ix_symbols_repo_id", "symbols", ["repo_id"])
    op.create_index("ix_symbols_file_id", "symbols", ["file_id"])
    op.create_index("ix_symbols_repo_name", "symbols", ["repo_id", "name"])
    op.create_index("ix_symbols_repo_qname", "symbols", ["repo_id", "qualified_name"])

    op.create_table(
        "symbol_edges",
        _id(),
        sa.Column("repo_id", pg.UUID(as_uuid=True),
                  sa.ForeignKey("repositories.id", ondelete="CASCADE"), nullable=False),
        sa.Column("src_symbol_id", pg.UUID(as_uuid=True),
                  sa.ForeignKey("symbols.id", ondelete="CASCADE"), nullable=False),
        sa.Column("dst_symbol_id", pg.UUID(as_uuid=True),
                  sa.ForeignKey("symbols.id", ondelete="CASCADE"), nullable=False),
        sa.Column("edge_type", sa.String(32), nullable=False),
    )
    op.create_index("ix_symbol_edges_repo_id", "symbol_edges", ["repo_id"])
    op.create_index("ix_edges_src", "symbol_edges", ["src_symbol_id"])
    op.create_index("ix_edges_dst", "symbol_edges", ["dst_symbol_id"])

    op.create_table(
        "chunks",
        _id(),
        sa.Column("repo_id", pg.UUID(as_uuid=True),
                  sa.ForeignKey("repositories.id", ondelete="CASCADE"), nullable=False),
        sa.Column("file_id", pg.UUID(as_uuid=True),
                  sa.ForeignKey("files.id", ondelete="CASCADE"), nullable=False),
        sa.Column("symbol_id", pg.UUID(as_uuid=True),
                  sa.ForeignKey("symbols.id", ondelete="SET NULL"), nullable=True),
        sa.Column("content", sa.Text, nullable=False),
        sa.Column("content_hash", sa.String(64), nullable=False),
        sa.Column("start_line", sa.Integer, nullable=False),
        sa.Column("end_line", sa.Integer, nullable=False),
        sa.Column("token_count", sa.Integer, nullable=False, server_default="0"),
        sa.Column("embedding", Vector(DIM), nullable=False),
        *_timestamps(),
    )
    op.create_index("ix_chunks_repo_id", "chunks", ["repo_id"])
    op.create_index("ix_chunks_file_id", "chunks", ["file_id"])
    op.create_index("ix_chunks_content_hash", "chunks", ["content_hash"])
    op.execute(
        "CREATE INDEX ix_chunks_embedding_hnsw ON chunks "
        "USING hnsw (embedding vector_cosine_ops)"
    )

    op.create_table(
        "memories",
        _id(),
        sa.Column("repo_id", pg.UUID(as_uuid=True),
                  sa.ForeignKey("repositories.id", ondelete="CASCADE"), nullable=False),
        sa.Column("author_type", sa.String(16), nullable=False),
        sa.Column("author_id", sa.String(255), nullable=True),
        sa.Column("source", sa.String(16), nullable=False),
        sa.Column("title", sa.String(300), nullable=False),
        sa.Column("body", sa.Text, nullable=False),
        sa.Column("tags", pg.ARRAY(sa.String), nullable=False, server_default=sa.text("'{}'::varchar[]")),
        sa.Column("anchor_symbol_id", pg.UUID(as_uuid=True),
                  sa.ForeignKey("symbols.id", ondelete="SET NULL"), nullable=True),
        sa.Column("anchor_path", sa.String(1024), nullable=True),
        sa.Column("embedding", Vector(DIM), nullable=False),
        *_timestamps(),
    )
    op.create_index("ix_memories_repo_id", "memories", ["repo_id"])
    op.execute(
        "CREATE INDEX ix_memories_embedding_hnsw ON memories "
        "USING hnsw (embedding vector_cosine_ops)"
    )

    op.create_table(
        "query_logs",
        _id(),
        sa.Column("repo_id", pg.UUID(as_uuid=True),
                  sa.ForeignKey("repositories.id", ondelete="CASCADE"), nullable=False),
        sa.Column("user_id", pg.UUID(as_uuid=True),
                  sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("question", sa.Text, nullable=False),
        sa.Column("answer", sa.Text, nullable=False),
        sa.Column("citations", pg.JSONB, nullable=False, server_default=sa.text("'[]'::jsonb")),
        sa.Column("verified_ratio", sa.Float, nullable=False, server_default="0"),
        sa.Column("latency_ms", sa.Integer, nullable=False, server_default="0"),
        sa.Column("token_usage", sa.Integer, nullable=False, server_default="0"),
        sa.Column("source", sa.String(16), nullable=False, server_default="dashboard"),
        *_timestamps(),
    )
    op.create_index("ix_query_logs_repo_id", "query_logs", ["repo_id"])

    op.create_table(
        "api_tokens",
        _id(),
        sa.Column("user_id", pg.UUID(as_uuid=True),
                  sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("repo_id", pg.UUID(as_uuid=True),
                  sa.ForeignKey("repositories.id", ondelete="CASCADE"), nullable=False),
        sa.Column("name", sa.String(120), nullable=False, server_default="mcp"),
        sa.Column("token_prefix", sa.String(12), nullable=False),
        sa.Column("token_hash", sa.String(64), nullable=False, unique=True),
        sa.Column("last_used_at", sa.DateTime(timezone=True), nullable=True),
        *_timestamps(),
    )
    op.create_index("ix_api_tokens_user_id", "api_tokens", ["user_id"])
    op.create_index("ix_api_tokens_repo_id", "api_tokens", ["repo_id"])
    op.create_index("ix_api_tokens_prefix", "api_tokens", ["token_prefix"])
    op.create_index("ix_api_tokens_hash", "api_tokens", ["token_hash"], unique=True)

    op.create_table(
        "usage_counters",
        _id(),
        sa.Column("user_id", pg.UUID(as_uuid=True),
                  sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("day", sa.Date, nullable=False),
        sa.Column("queries_count", sa.Integer, nullable=False, server_default="0"),
        sa.UniqueConstraint("user_id", "day", name="uq_usage_user_day"),
    )
    op.create_index("ix_usage_counters_user_id", "usage_counters", ["user_id"])


def downgrade() -> None:
    for t in (
        "usage_counters", "api_tokens", "query_logs", "memories",
        "chunks", "symbol_edges", "symbols", "files", "repositories", "users",
    ):
        op.drop_table(t)
