"""Enable pgvector and add embedding_vector column

Revision ID: 001
Revises: 
Create Date: 2026-08-31

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

# revision identifiers
revision: str = "001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

def upgrade() -> None:
    # Detect dialect - only run pgvector steps on PostgreSQL
    bind = op.get_bind()
    dialect = bind.dialect.name if bind else ""
    if dialect == "postgresql":
        # Enable pgvector extension
        op.execute("CREATE EXTENSION IF NOT EXISTS vector")
        # Add vector column if not exists
        # Use Vector type via pgvector
        # Note: dimension configurable via EMBEDDING_DIMENSION, default 1536
        # For migration, use 1536; ALTER later if dimension changes
        op.execute("""
            DO $$ BEGIN
                IF NOT EXISTS (
                    SELECT 1 FROM information_schema.columns 
                    WHERE table_name='memories' AND column_name='embedding_vector'
                ) THEN
                    ALTER TABLE memories ADD COLUMN embedding_vector vector(1536);
                END IF;
            END $$;
        """)
        # Create HNSW index for cosine similarity (requires pgvector 0.5+)
        # Use IVFFLAT as fallback if HNSW not available (needs rows)
        op.execute("""
            CREATE INDEX IF NOT EXISTS ix_memories_embedding_vector
            ON memories USING hnsw (embedding_vector vector_cosine_ops);
        """)
        # Keep legacy embedding column for fallback
    else:
        # SQLite / other: ensure embedding_vector column exists as TEXT via fallback
        # SQLAlchemy's VectorCompat will handle this, but we ensure column exists
        # For SQLite, we need to add column as TEXT if not exists
        try:
            op.execute("ALTER TABLE memories ADD COLUMN embedding_vector TEXT")
        except Exception:
            pass  # column may already exist or error ignored


def downgrade() -> None:
    bind = op.get_bind()
    dialect = bind.dialect.name if bind else ""
    if dialect == "postgresql":
        op.execute("DROP INDEX IF EXISTS ix_memories_embedding_vector")
        op.execute("ALTER TABLE memories DROP COLUMN IF EXISTS embedding_vector")
        # Do not drop extension automatically to avoid breaking other uses
        # op.execute("DROP EXTENSION IF EXISTS vector")
    else:
        try:
            op.execute("ALTER TABLE memories DROP COLUMN embedding_vector")
        except Exception:
            pass
