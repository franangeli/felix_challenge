import re

from sqlalchemy import text

from newstracker.demo.data import ITEMS, demo_articles
from newstracker.enrich.embeddings import HashEmbedder
from newstracker.ontology import load_ontology
from tests.conftest import requires_db


def test_demo_items_are_labelled_synthetic_and_cover_all_companies():
    arts = demo_articles()
    assert all(a["source_name"] == "Synthetic Demo Feed" and "example.com" in a["link"] for a in arts)
    assert all("Synthetic demo article" in a["description"] for a in arts)
    assert {c.slug for c in load_ontology().companies} <= {slug for slug, *_ in ITEMS}


@requires_db
def test_demo_load_fills_gold_for_all_companies_and_is_idempotent():
    from newstracker import db
    from newstracker.demo.load import load_demo

    db.upgrade()
    engine = db.get_engine()
    with engine.begin() as conn:
        conn.execute(text("TRUNCATE bronze.article_raw, bronze.api_response, silver.article CASCADE"))
    first = load_demo(engine, HashEmbedder())
    assert first["inserted"] == len(ITEMS)
    assert load_demo(engine, HashEmbedder())["inserted"] == 0
    with engine.connect() as conn:
        companies = conn.execute(text("SELECT count(DISTINCT company_slug) FROM gold.article_view")).scalar()
        assert companies == 11
        rainforest = conn.execute(
            text("SELECT count(*) FROM gold.article_view WHERE title ILIKE '%rainforest%'")
        ).scalar()
        assert rainforest == 0


def test_demo_has_a_real_acquisition_story_for_every_company():
    # "What has the news said about acquisitions at X?" must find an actual M&A story in demo mode,
    # not only partnerships or contracts tagged as deals.
    from newstracker.enrich.topics import tag_topics

    onto = load_ontology()
    acquired = {
        slug
        for slug, _h, title, desc, _s, kw in ITEMS
        if "deals" in tag_topics(onto, title, desc, kw)
        and re.search(r"\bacqui|\bmerger\b|\bbuy(s|ing)?\b", title, re.I)
    }
    assert {c.slug for c in onto.companies} <= acquired
