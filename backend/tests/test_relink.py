import json
from pathlib import Path

from sqlalchemy import text

from newstracker.enrich.embeddings import HashEmbedder
from newstracker.transform.relink import diff_links
from tests.conftest import requires_db
from tests.test_pipeline_db import load_raw

FIXTURES = json.loads((Path(__file__).parent / "fixtures" / "relevance_articles.json").read_text())


def test_diff_links_added_removed_changed():
    old = {1: (0.7, ("Google",)), 2: (0.7, ("AWS",)), 3: (1.0, ("Nvidia",))}
    new = {1: (1.0, ("Google",)), 3: (1.0, ("Nvidia",)), 4: (1.0, ("Walmart",))}
    d = diff_links(old, new)
    assert (d.added, d.removed, d.changed) == ({4}, {2}, {1})
    assert d.any


def test_diff_links_same_is_empty():
    links = {1: (1.0, ("Google",))}
    assert not diff_links(links, dict(links)).any


@requires_db
def test_relink_removes_noisy_links_and_is_idempotent():
    from newstracker import db
    from newstracker.enrich.gold import run_enrich
    from newstracker.ontology import load_ontology
    from newstracker.ontology.seed import seed_ontology
    from newstracker.transform.relink import run_relink
    from newstracker.transform.silver import run_transform

    db.upgrade()
    engine = db.get_engine()
    dns = next(a for a in FIXTURES if a["title"].startswith("DNS Zone"))
    with engine.begin() as conn:
        conn.execute(text("TRUNCATE bronze.article_raw, bronze.api_response, silver.article CASCADE"))
        seed_ontology(conn, load_ontology())
        load_raw(
            conn,
            [
                {
                    "article_id": "noisy",
                    "title": dns["title"],
                    "description": dns["description"],
                    "keywords": dns["keywords"],
                    "pubDate": "2026-11-27 08:00:00",
                },
                {
                    "article_id": "real",
                    "title": "Google unveils new Gemini AI model for developers",
                    "pubDate": "2026-11-27 09:00:00",
                },
            ],
        )
    run_transform(engine)
    with engine.begin() as conn:  # simulate the links the old rule wrote
        conn.execute(
            text("""INSERT INTO silver.article_company (article_id, company_id, confidence, matched_terms)
                    SELECT 'noisy', id, 0.7, ARRAY['Google'] FROM ontology.company
                    WHERE slug IN ('alphabet', 'amazon')""")
        )
        ledger_before = conn.execute(text("SELECT count(*) FROM ops.credit_ledger")).scalar_one()
    embedder = HashEmbedder()
    while run_enrich(engine, embedder).articles:
        pass

    s = run_relink(engine, embedder)
    assert (s.linked_before, s.linked_after, s.removed, s.added, s.changed_articles) == (2, 1, 2, 0, 1)

    with engine.connect() as conn:
        count = lambda sql: conn.execute(text(sql)).scalar_one()  # noqa: E731
        assert count("SELECT count(*) FROM silver.article_company WHERE article_id = 'noisy'") == 0
        assert count("SELECT count(*) FROM gold.article_fact WHERE article_id = 'noisy'") == 0
        assert count("SELECT count(*) FROM gold.article_embedding WHERE article_id = 'noisy'") == 0
        assert count("SELECT count(*) FROM gold.article_fact WHERE article_id = 'real'") == 1
        assert count("SELECT count(*) FROM ops.credit_ledger") == ledger_before

    assert run_relink(engine, embedder).changed_articles == 0
