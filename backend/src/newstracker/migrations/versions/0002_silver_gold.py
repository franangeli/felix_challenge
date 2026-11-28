"""Silver and gold layers (ADR 0001).

Revision ID: 0002
Revises: 0001
"""

from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None

EMBEDDING_DIM = 384  # BAAI/bge-small-en-v1.5 (ADR 0006: local embeddings, fixed dimension)


def upgrade() -> None:
    op.execute(
        """
        CREATE TABLE silver.article (
            article_id       text PRIMARY KEY REFERENCES bronze.article_raw(article_id),
            title            text,
            description      text,
            link             text,
            source_id        text,
            source_name      text,
            source_url       text,
            source_priority  int,
            language         text,
            country          text[],
            category         text[],
            keywords         text[],
            creator          text[],
            image_url        text,
            pub_date         timestamptz,
            newsdata_sentiment text,
            sentiment_stats  jsonb,
            ai_tag           text[],
            norm_title       text,
            duplicate_of     text REFERENCES silver.article(article_id),
            transformed_at   timestamptz NOT NULL DEFAULT now(),
            enriched_at      timestamptz
        );
        CREATE INDEX silver_article_norm_title_idx ON silver.article (norm_title, pub_date);
        CREATE INDEX silver_article_unenriched_idx ON silver.article (transformed_at) WHERE enriched_at IS NULL;

        CREATE TABLE silver.article_company (
            article_id    text NOT NULL REFERENCES silver.article(article_id) ON DELETE CASCADE,
            company_id    int  NOT NULL REFERENCES ontology.company(id),
            confidence    real NOT NULL,
            matched_terms text[] NOT NULL,
            PRIMARY KEY (article_id, company_id)
        );
        """
    )
    op.execute(
        f"""
        CREATE TABLE gold.article_embedding (
            article_id  text PRIMARY KEY REFERENCES silver.article(article_id) ON DELETE CASCADE,
            model       text NOT NULL,
            embedding   vector({EMBEDDING_DIM}) NOT NULL
        );
        CREATE INDEX article_embedding_hnsw ON gold.article_embedding USING hnsw (embedding vector_cosine_ops);

        CREATE TABLE gold.article_fact (
            article_id   text NOT NULL REFERENCES silver.article(article_id) ON DELETE CASCADE,
            company_id   int  NOT NULL REFERENCES ontology.company(id),
            pub_date     timestamptz,
            confidence   real NOT NULL,
            tone_label   text NOT NULL CHECK (tone_label IN ('positive', 'neutral', 'negative')),
            tone_score   real NOT NULL,
            tone_source  text NOT NULL,
            topics       text[] NOT NULL,
            enriched_at  timestamptz NOT NULL DEFAULT now(),
            PRIMARY KEY (article_id, company_id)
        );
        CREATE INDEX article_fact_company_date_idx ON gold.article_fact (company_id, pub_date DESC);

        CREATE VIEW gold.article_view AS
        SELECT f.article_id, f.company_id, c.slug AS company_slug, c.name AS company_name,
               f.pub_date, f.confidence, f.tone_label, f.tone_score, f.tone_source, f.topics,
               a.title, a.description, a.link, a.source_name, a.source_url, a.image_url, a.keywords
        FROM gold.article_fact f
        JOIN silver.article a USING (article_id)
        JOIN ontology.company c ON c.id = f.company_id;

        CREATE VIEW gold.company_daily AS
        SELECT company_id, date_trunc('day', pub_date) AS day,
               count(*) AS articles,
               avg(tone_score) AS avg_tone,
               count(*) FILTER (WHERE tone_label = 'positive') AS positive,
               count(*) FILTER (WHERE tone_label = 'neutral') AS neutral,
               count(*) FILTER (WHERE tone_label = 'negative') AS negative
        FROM gold.article_fact
        GROUP BY company_id, date_trunc('day', pub_date);
        """
    )


def downgrade() -> None:
    op.execute("DROP VIEW IF EXISTS gold.company_daily, gold.article_view")
    op.execute("DROP TABLE IF EXISTS gold.article_fact, gold.article_embedding")
    op.execute("DROP TABLE IF EXISTS silver.article_company, silver.article")
