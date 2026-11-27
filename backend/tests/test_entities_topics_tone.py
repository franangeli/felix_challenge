import pytest

from newstracker.enrich.tone import compute_tone
from newstracker.enrich.topics import tag_topics
from newstracker.ontology import load_ontology
from newstracker.transform.entities import resolve_entities
from newstracker.transform.normalize import normalize


def slugs(title, description=None, keywords=None):
    return {m.company_slug for m in resolve_entities(load_ontology(), title, description, keywords)}


@pytest.mark.parametrize(
    "title, expected",
    [
        ("Amazon shares jump after AWS re:Invent announcements", {"amazon"}),
        ("Fires spread across the Amazon rainforest", set()),
        ("Google unveils new Gemini AI model", {"alphabet"}),
        ("GE Vernova wins turbine order", set()),
        ("GE Aerospace raises engine delivery outlook", {"ge_aerospace"}),
        ("All is well in the markets today", set()),
        ("Welltower expands senior housing portfolio", {"welltower"}),
        ("Lilly Allen announces tour", set()),
        ("Eli Lilly's Zepbound sales beat estimates", {"eli_lilly"}),
        ("Nvidia and Microsoft partner on data centers", {"nvidia"}),
        ("Walmart and Amazon battle over holiday deliveries", {"walmart", "amazon"}),
    ],
)
def test_entity_resolution(title, expected):
    assert slugs(title) == expected


def test_description_match_has_lower_confidence():
    m = resolve_entities(load_ontology(), "Big Tech roundup", "ExxonMobil cut its capex plan", None)
    assert m[0].company_slug == "exxon" and m[0].confidence == pytest.approx(0.7)


def test_topics_multi_label_and_other():
    onto = load_ontology()
    assert set(tag_topics(onto, "Nvidia beats earnings estimates as shares rally", None, None)) >= {
        "earnings",
        "markets",
    }
    assert tag_topics(onto, "A quiet day", None, None) == ["other"]


def test_tone_prefers_newsdata_then_vader():
    t = compute_tone("x", None, "negative", {"positive": 10, "neutral": 20, "negative": 70})
    assert t.source == "newsdata" and t.label == "negative" and t.score == pytest.approx(-0.6)
    v = compute_tone("Record profits and a stunning, excellent rally", None, None, None)
    assert v.source == "vader" and v.label == "positive"
    assert compute_tone("Massive layoffs, lawsuit and terrible losses", None).label == "negative"


def test_normalize_drops_placeholders_and_html():
    rec = normalize(
        {
            "article_id": "a1",
            "title": "  <b>Nvidia</b> &amp; partners ",
            "content": "ONLY AVAILABLE IN PAID PLANS",
            "ai_region": "ONLY AVAILABLE IN CORPORATE PLANS",
            "keywords": ["chips", None, ""],
            "pubDate": "2026-11-26 10:00:00",
            "sentiment": "Positive",
        }
    )
    assert rec["title"] == "Nvidia & partners"
    assert rec["keywords"] == ["chips"]
    assert rec["newsdata_sentiment"] == "positive"
    assert rec["norm_title"] == "nvidia partners"
