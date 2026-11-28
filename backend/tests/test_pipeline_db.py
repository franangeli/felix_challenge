import json

from sqlalchemy import text

from newstracker.enrich.embeddings import HashEmbedder
from tests.conftest import requires_db


def load_raw(conn, items):
    resp = conn.execute(
        text("""INSERT INTO bronze.api_response (query_group, params, http_status, body)
                                VALUES ('test', '{}', 200, '{}') RETURNING id""")
    ).scalar_one()
    for it in items:
        conn.execute(
            text("""INSERT INTO bronze.article_raw (article_id, first_response_id, query_group, payload)
                             VALUES (:id, :r, 'test', CAST(:p AS jsonb))"""),
            {"id": it["article_id"], "r": resp, "p": json.dumps(it)},
        )


@requires_db
def test_bronze_to_gold():
    from newstracker import db
    from newstracker.enrich.gold import run_enrich
    from newstracker.ontology import load_ontology
    from newstracker.ontology.seed import seed_ontology
    from newstracker.transform.silver import run_transform

    db.upgrade()
    engine = db.get_engine()
    with engine.begin() as conn:
        conn.execute(text("TRUNCATE bronze.article_raw, bronze.api_response, silver.article CASCADE"))
        seed_ontology(conn, load_ontology())
        load_raw(
            conn,
            [
                {
                    "article_id": "p1",
                    "title": "Amazon shares rally after strong earnings",
                    "description": "AWS revenue beat estimates.",
                    "pubDate": "2026-11-26 08:00:00",
                    "source_id": "wire1",
                },
                {
                    "article_id": "p2",
                    "title": "Amazon shares rally after strong earnings",
                    "description": "Syndicated copy.",
                    "pubDate": "2026-11-26 09:00:00",
                    "source_id": "wire2",
                },
                {
                    "article_id": "p3",
                    "title": "Deforestation in the Amazon rainforest accelerates",
                    "pubDate": "2026-11-26 08:00:00",
                },
                {
                    "article_id": "p4",
                    "title": "Nvidia faces new export controls",
                    "description": "Regulators tighten rules.",
                    "pubDate": "2026-11-26 07:00:00",
                    "sentiment": "negative",
                },
            ],
        )

    t = run_transform(engine)
    assert (t.processed, t.duplicates, t.linked, t.unlinked) == (4, 1, 2, 1)
    assert run_transform(engine).processed == 0  # incremental

    e = run_enrich(engine, HashEmbedder())
    assert e.facts == 2 and e.embedded == 2
    assert run_enrich(engine, HashEmbedder()).articles == 0

    with engine.connect() as conn:
        rows = {r.company_slug: r for r in conn.execute(text("SELECT * FROM gold.article_view")).all()}
        assert set(rows) == {"amazon", "nvidia"}
        assert "earnings" in rows["amazon"].topics
        assert rows["nvidia"].tone_label == "negative" and rows["nvidia"].tone_source == "newsdata"
        assert "regulation" in rows["nvidia"].topics
        n = conn.execute(text("SELECT count(*) FROM gold.article_embedding")).scalar()
        assert n == 2
