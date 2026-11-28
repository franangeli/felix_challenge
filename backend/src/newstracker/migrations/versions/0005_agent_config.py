"""Versioned agent prompts and parameters + audit log (ADR 0011).

Revision ID: 0005
Revises: 0004
"""

from alembic import op

revision = "0005"
down_revision = "0004"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        """
        CREATE TABLE agent.config_version (
            id          bigserial PRIMARY KEY,
            kind        text NOT NULL CHECK (kind IN ('prompt', 'params')),
            name        text NOT NULL,
            version     int NOT NULL,
            body        text,
            params      jsonb,
            note        text,
            author      text NOT NULL DEFAULT 'admin',
            created_at  timestamptz NOT NULL DEFAULT now(),
            UNIQUE (name, version)
        );

        CREATE TABLE agent.config_active (
            name          text PRIMARY KEY,
            version       int NOT NULL,
            activated_at  timestamptz NOT NULL DEFAULT now()
        );

        CREATE TABLE agent.config_event (
            id            bigserial PRIMARY KEY,
            at            timestamptz NOT NULL DEFAULT now(),
            name          text NOT NULL,
            action        text NOT NULL CHECK (action IN ('seed', 'publish', 'rollback')),
            from_version  int,
            to_version    int NOT NULL,
            note          text,
            author        text NOT NULL DEFAULT 'admin'
        );

        -- Try it: the draft a run was made with, so publish can require a successful try of that exact draft.
        ALTER TABLE agent.run ADD COLUMN draft_hash text;
        """
    )


def downgrade() -> None:
    op.execute(
        """
        ALTER TABLE agent.run DROP COLUMN IF EXISTS draft_hash;
        DROP TABLE IF EXISTS agent.config_event, agent.config_active, agent.config_version;
        """
    )
