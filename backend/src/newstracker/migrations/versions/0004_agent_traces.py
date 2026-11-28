"""Agent traces: one run per question, one span per node execution (ADR 0011).

Revision ID: 0004
Revises: 0003
"""

from alembic import op

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        """
        CREATE SCHEMA IF NOT EXISTS agent;

        CREATE TABLE agent.run (
            run_id          uuid PRIMARY KEY,
            created_at      timestamptz NOT NULL DEFAULT now(),
            question        text NOT NULL,
            lang            text,
            route           text,
            status          text NOT NULL CHECK (status IN ('ok', 'out_of_scope', 'error')),
            companies       text[] NOT NULL DEFAULT '{}',
            topics          text[] NOT NULL DEFAULT '{}',
            period_days     int,
            total_ms        int NOT NULL,
            input_tokens    int,
            output_tokens   int,
            cost_usd        numeric(10, 6),
            provider        text,
            model           text,
            prompt_version  text,
            params_version  text,
            is_draft        boolean NOT NULL DEFAULT false,
            citations       int NOT NULL DEFAULT 0,
            retries         int NOT NULL DEFAULT 0,
            answer          jsonb,
            error           text
        );
        CREATE INDEX run_created_idx ON agent.run (created_at DESC);
        CREATE INDEX run_route_idx ON agent.run (route, created_at DESC);

        CREATE TABLE agent.span (
            id              bigserial PRIMARY KEY,
            run_id          uuid NOT NULL REFERENCES agent.run (run_id) ON DELETE CASCADE,
            seq             int NOT NULL,
            node            text NOT NULL,
            attempt         int NOT NULL DEFAULT 1,
            started_at      timestamptz NOT NULL,
            offset_ms       int NOT NULL,
            duration_ms     int NOT NULL,
            status          text NOT NULL CHECK (status IN ('ok', 'error')),
            input           jsonb,
            output          jsonb,
            prompt          text,
            raw_response    text,
            input_tokens    int,
            output_tokens   int,
            model           text,
            error           text,
            UNIQUE (run_id, seq)
        );
        CREATE INDEX span_node_idx ON agent.span (node, started_at DESC);
        """
    )


def downgrade() -> None:
    op.execute("DROP SCHEMA IF EXISTS agent CASCADE")
