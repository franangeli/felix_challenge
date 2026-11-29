"""Expose NewsData source_priority in gold.article_view; one prompt label format in traces.

- source_priority (NewsData popularity rank, lower = bigger outlet) lets the agent rank sources and
  the UI show a source tier.
- Runs traced before the prompt registry used "summarize_v1"; the registry writes "summarize@v1".

Revision ID: 0006
Revises: 0005
"""

from alembic import op

revision = "0006"
down_revision = "0005"
branch_labels = None
depends_on = None

_VIEW = """
CREATE OR REPLACE VIEW gold.article_view AS
SELECT f.article_id, f.company_id, c.slug AS company_slug, c.name AS company_name,
       f.pub_date, f.confidence, f.tone_label, f.tone_score, f.tone_source, f.topics,
       a.title, a.description, a.link, a.source_name, a.source_url, a.image_url, a.keywords{extra}
FROM gold.article_fact f
JOIN silver.article a USING (article_id)
JOIN ontology.company c ON c.id = f.company_id;
"""


def upgrade() -> None:
    op.execute(_VIEW.format(extra=", a.source_priority"))
    op.execute("UPDATE agent.run SET prompt_version = 'summarize@v1' WHERE prompt_version = 'summarize_v1'")


def downgrade() -> None:
    op.execute("DROP VIEW IF EXISTS gold.article_view CASCADE")
    op.execute(_VIEW.format(extra=""))
