"""Core schemas: ontology, ops, bronze (ADR 0001, 0003, 0004).

Revision ID: 0001
Revises:
"""

from alembic import op

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")
    for schema in ("ontology", "ops", "bronze", "silver", "gold"):
        op.execute(f"CREATE SCHEMA IF NOT EXISTS {schema}")

    op.execute(
        """
        CREATE TABLE ontology.query_group (
            slug        text PRIMARY KEY,
            query       text NOT NULL CHECK (length(query) <= 100),
            volume      text NOT NULL CHECK (volume IN ('high', 'low'))
        );
        CREATE TABLE ontology.company (
            id          serial PRIMARY KEY,
            slug        text UNIQUE NOT NULL,
            name        text NOT NULL,
            sector      text NOT NULL,
            query_group text NOT NULL REFERENCES ontology.query_group(slug)
        );
        CREATE TABLE ontology.ticker (
            ticker      text PRIMARY KEY,
            company_id  int NOT NULL REFERENCES ontology.company(id) ON DELETE CASCADE
        );
        CREATE TABLE ontology.term (
            id          serial PRIMARY KEY,
            company_id  int NOT NULL REFERENCES ontology.company(id) ON DELETE CASCADE,
            term        text NOT NULL,
            kind        text NOT NULL CHECK (kind IN ('alias', 'exclusion')),
            UNIQUE (company_id, term, kind)
        );
        CREATE TABLE ontology.topic (
            slug        text PRIMARY KEY,
            name        text NOT NULL,
            keywords    text[] NOT NULL
        );
        """
    )

    op.execute(
        """
        CREATE TABLE ops.ingest_run (
            run_id        uuid PRIMARY KEY,
            started_at    timestamptz NOT NULL DEFAULT now(),
            finished_at   timestamptz,
            status        text NOT NULL DEFAULT 'running'
                          CHECK (status IN ('running', 'success', 'partial', 'failed', 'skipped')),
            requests      int NOT NULL DEFAULT 0,
            credits       int NOT NULL DEFAULT 0,
            new_articles  int NOT NULL DEFAULT 0,
            message       text
        );
        CREATE TABLE ops.credit_ledger (
            id            bigserial PRIMARY KEY,
            run_id        uuid REFERENCES ops.ingest_run(run_id),
            called_at     timestamptz NOT NULL DEFAULT now(),
            query_group   text NOT NULL,
            page          int NOT NULL DEFAULT 1,
            http_status   int,
            error_code    text,
            credits       int NOT NULL DEFAULT 0,
            results       int NOT NULL DEFAULT 0,
            new_articles  int NOT NULL DEFAULT 0,
            api_remaining int
        );
        CREATE INDEX credit_ledger_called_at_idx ON ops.credit_ledger (called_at);
        CREATE TABLE ops.query_group_state (
            query_group    text PRIMARY KEY REFERENCES ontology.query_group(slug),
            watermark      timestamptz,
            last_polled_at timestamptz,
            yield_ewma     double precision NOT NULL DEFAULT 5.0,
            polls          int NOT NULL DEFAULT 0
        );
        CREATE TABLE ops.llm_call (
            id            bigserial PRIMARY KEY,
            created_at    timestamptz NOT NULL DEFAULT now(),
            request_id    text,
            node          text NOT NULL,
            provider      text NOT NULL,
            model         text NOT NULL,
            input_tokens  int,
            output_tokens int,
            latency_ms    int,
            error         text
        );
        CREATE TABLE ops.rejected_record (
            id          bigserial PRIMARY KEY,
            created_at  timestamptz NOT NULL DEFAULT now(),
            stage       text NOT NULL,
            ref         text,
            reason      text NOT NULL,
            payload     jsonb
        );
        """
    )

    op.execute(
        """
        CREATE TABLE bronze.api_response (
            id            bigserial PRIMARY KEY,
            run_id        uuid REFERENCES ops.ingest_run(run_id),
            query_group   text NOT NULL,
            requested_at  timestamptz NOT NULL DEFAULT now(),
            params        jsonb NOT NULL,
            http_status   int NOT NULL,
            credits       int NOT NULL DEFAULT 0,
            body          jsonb
        );
        CREATE TABLE bronze.article_raw (
            article_id        text PRIMARY KEY,
            first_response_id bigint REFERENCES bronze.api_response(id),
            query_group       text NOT NULL,
            payload           jsonb NOT NULL,
            first_seen_at     timestamptz NOT NULL DEFAULT now(),
            last_seen_at      timestamptz NOT NULL DEFAULT now(),
            transformed_at    timestamptz
        );
        CREATE INDEX article_raw_untransformed_idx ON bronze.article_raw (first_seen_at)
            WHERE transformed_at IS NULL;
        """
    )


def downgrade() -> None:
    for schema in ("gold", "silver", "bronze", "ops", "ontology"):
        op.execute(f"DROP SCHEMA IF EXISTS {schema} CASCADE")
