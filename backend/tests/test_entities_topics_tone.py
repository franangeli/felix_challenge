import json
from pathlib import Path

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
    m = resolve_entities(load_ontology(), "Big Tech roundup", "ExxonMobil (XOM) cut its capex plan", None)
    assert m[0].company_slug == "exxon" and m[0].confidence == pytest.approx(0.7)


RELEVANCE_FIXTURES = json.loads((Path(__file__).parent / "fixtures" / "relevance_articles.json").read_text())


@pytest.mark.parametrize("article", RELEVANCE_FIXTURES, ids=lambda a: a["title"][:40])
def test_relevance_real_articles(article):
    """Real NewsData articles (ADR 0009): passing mentions in tutorials must not link."""
    assert slugs(article["title"], article["description"], article["keywords"]) == set(article["expected"])


def test_relevance_title_link_has_full_confidence():
    m = resolve_entities(load_ontology(), "Los Angeles schools block Google's AI features", None, None)
    assert [(x.company_slug, x.confidence) for x in m] == [("alphabet", 1.0)]


@pytest.mark.parametrize(
    "title, description, keywords, expected",
    [
        # single passing strong mention in the description: no link
        ("Ten tips for cloud backups", "Store copies on Google Drive or anywhere else.", None, set()),
        # strong + second mention in the lede: link
        ("Big Tech roundup", "Google said on Monday that Google Cloud revenue grew.", None, {"alphabet"}),
        # strong + ticker in the lede: link
        ("Market wrap", "Walmart (WMT) shares rose after results.", None, {"walmart"}),
        # mentions only beyond the lede: no link
        ("Long blog post", "x " * 200 + "Google Google Google GOOGL", None, set()),
        # alias (product) only in the description: no link
        ("Streaming wars heat up", "YouTube and YouTube Shorts gained viewers.", None, set()),
        # weak term alone in the title: no link
        ("The alphabet of modern finance", None, None, set()),
        ("Linde wins chess open", None, None, set()),
        # weak term plus another term of the company: link
        ("Alphabet shares rise as Google Cloud grows", None, None, {"alphabet"}),
        ("Lilly raises guidance on Mounjaro demand", None, None, {"eli_lilly"}),
        ("Berkshire buys more stock", "Warren Buffett's company disclosed the stake.", None, {"berkshire"}),
        ("Berkshire County fair opens", None, None, set()),
        (
            "Berkshire buys more stock",
            "Berkshire Hathaway disclosed the stake on Friday.",
            None,
            {"berkshire"},
        ),
    ],
)
def test_relevance_rule(title, description, keywords, expected):
    assert slugs(title, description, keywords) == expected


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


@pytest.mark.parametrize(
    "title, source_id",
    [
        ("How to reduce your AWS bill: 3 quick wins that break nothing", "devto"),
        ("Converting Pasted Google Docs and Rich Text to Clean Markdown in Vanilla JS", "devto"),
        ("Google Cloud Pub/Sub vs. AWS SNS and SQS: One Java API for Both With MultiCloudJ", "dzone"),
    ],
)
def test_developer_tutorial_sources_never_link(title, source_id):
    """Developer how-to platforms (ontology excluded_sources) name AWS/Google in titles but are not news."""
    assert resolve_entities(load_ontology(), title, None, None, source_id=source_id) == []


def test_same_title_from_a_news_source_still_links():
    m = resolve_entities(
        load_ontology(), "AWS Nitro Sandboxes give AI agents a place to run", None, None, "cnbc"
    )
    assert [x.company_slug for x in m] == ["amazon"]
