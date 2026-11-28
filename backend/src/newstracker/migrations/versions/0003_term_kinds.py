"""Ontology term kinds strong / alias / weak / exclusion (ADR 0009).

Revision ID: 0003
Revises: 0002
"""

from alembic import op

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("ALTER TABLE ontology.term DROP CONSTRAINT IF EXISTS term_kind_check")
    op.execute(
        "ALTER TABLE ontology.term ADD CONSTRAINT term_kind_check "
        "CHECK (kind IN ('strong', 'alias', 'weak', 'exclusion'))"
    )


def downgrade() -> None:
    op.execute("DELETE FROM ontology.term WHERE kind IN ('strong', 'weak')")
    op.execute("ALTER TABLE ontology.term DROP CONSTRAINT IF EXISTS term_kind_check")
    op.execute(
        "ALTER TABLE ontology.term ADD CONSTRAINT term_kind_check CHECK (kind IN ('alias', 'exclusion'))"
    )
