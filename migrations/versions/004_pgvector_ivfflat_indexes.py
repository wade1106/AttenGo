"""Add pgvector ivfflat indexes for knowledge_chunks and faq_items.

Revision ID: 004
Revises: 003
Create Date: 2026-03-30
"""
from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = "004"
down_revision = "003"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # ivfflat indexes require the vector extension (already enabled in migration 003).
    # lists=100 is a reasonable default for datasets up to ~1M rows.
    # Note: CONCURRENTLY is omitted here because it cannot run inside a transaction block.
    op.execute(sa.text(
        """
        CREATE INDEX IF NOT EXISTS ix_knowledge_chunks_embedding_ivfflat
        ON knowledge_chunks
        USING ivfflat (embedding vector_cosine_ops)
        WITH (lists = 100)
        """
    ))

    op.execute(sa.text(
        """
        CREATE INDEX IF NOT EXISTS ix_faq_items_embedding_ivfflat
        ON faq_items
        USING ivfflat (embedding vector_cosine_ops)
        WITH (lists = 100)
        """
    ))


def downgrade() -> None:
    op.execute(sa.text("DROP INDEX IF EXISTS ix_faq_items_embedding_ivfflat"))
    op.execute(sa.text("DROP INDEX IF EXISTS ix_knowledge_chunks_embedding_ivfflat"))