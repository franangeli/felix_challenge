from datetime import date

import pytest

from newstracker.api.overview import (
    board_columns,
    dedupe_feed,
    delta,
    fill_days,
    pick_highlight,
    report_summary,
)


@pytest.mark.parametrize(
    "cur, prev, expected",
    [
        (12, 10, {"value": 12, "previous": 10, "change": 2, "pct": 20.0}),
        (5, 0, {"value": 5, "previous": 0, "change": 5, "pct": None}),
        (0, 4, {"value": 0, "previous": 4, "change": -4, "pct": -100.0}),
        (None, 0.2, {"value": None, "previous": 0.2, "change": None, "pct": None}),
    ],
)
def test_delta(cur, prev, expected):
    assert delta(cur, prev) == expected


def test_fill_days_zero_fills_and_orders():
    rows = [{"day": date(2026, 11, 27), "articles": 4}, {"day": date(2026, 11, 25), "articles": 2}]
    out = fill_days(rows, days=4, today=date(2026, 11, 28))
    assert [(d["day"], d["articles"]) for d in out] == [
        ("2026-11-25", 2),
        ("2026-11-26", 0),
        ("2026-11-27", 4),
        ("2026-11-28", 0),
    ]


def test_pick_highlight_prefers_largest_non_other_cluster():
    clusters = [
        {"company_slug": "nvidia", "topic": "other", "articles": 9, "avg_tone": 0.1},
        {"company_slug": "alphabet", "topic": "legal", "articles": 4, "avg_tone": -0.3},
        {"company_slug": "amazon", "topic": "deals", "articles": 4, "avg_tone": 0.2},
        {"company_slug": "walmart", "topic": "operations", "articles": 2, "avg_tone": 0.0},
    ]
    # ties broken by the stronger tone (more newsworthy), then slug
    assert pick_highlight(clusters)["company_slug"] == "alphabet"


def test_pick_highlight_none_when_only_other():
    assert pick_highlight([{"company_slug": "x", "topic": "other", "articles": 3, "avg_tone": 0}]) is None
    assert pick_highlight([]) is None


def test_dedupe_feed_collapses_syndicated_titles():
    rows = [
        {
            "article_id": "a",
            "title": "Nvidia sends message to partners; stop shipping chips",
            "source_name": "Google News",
        },
        {
            "article_id": "b",
            "title": "Nvidia sends message to partners; stop shipping chips - The Times of India",
            "source_name": "ToI",
        },
        {"article_id": "c", "title": "Walmart raises outlook | Reuters", "source_name": "Reuters"},
        {"article_id": "d", "title": "Walmart raises outlook", "source_name": "AP"},
        {"article_id": "e", "title": "Something else entirely", "source_name": "X"},
    ]
    assert [r["article_id"] for r in dedupe_feed(rows, limit=8)] == ["a", "c", "e"]
    assert len(dedupe_feed(rows, limit=2)) == 2


def test_board_columns_by_tone_and_topic():
    rows = [
        {
            "article_id": "a",
            "title": "Nvidia beats",
            "tone_label": "positive",
            "topics": ["earnings", "markets"],
        },
        {
            "article_id": "b",
            "title": "Nvidia beats - Reuters",
            "tone_label": "positive",
            "topics": ["earnings"],
        },
        {"article_id": "c", "title": "Probe opened", "tone_label": "negative", "topics": ["regulation"]},
        {"article_id": "d", "title": "Plain", "tone_label": None, "topics": []},
    ]
    tone = board_columns(rows, "tone", ["earnings", "markets", "regulation"], 30)
    assert [(c["key"], c["count"]) for c in tone] == [("positive", 1), ("neutral", 1), ("negative", 1)]
    topic = {
        c["key"]: c["count"] for c in board_columns(rows, "topic", ["earnings", "markets", "regulation"], 30)
    }
    assert topic == {"earnings": 1, "markets": 1, "regulation": 1, "other": 1}
    assert len(board_columns(rows * 1, "tone", [], 0)[0]["articles"]) == 0


def test_report_summary_sum_and_weighted_tone():
    rows = [{"key": "a", "label": "A", "value": 4, "n": 4}, {"key": "b", "label": "B", "value": 6, "n": 6}]
    assert report_summary(rows, "articles") == {
        "total": 10,
        "highest": {"key": "b", "label": "B", "value": 6},
    }
    tone = [
        {"key": "a", "label": "A", "value": 0.5, "n": 1},
        {"key": "b", "label": "B", "value": -0.1, "n": 3},
    ]
    assert (
        report_summary(tone, "tone")["total"] == 0.05
        and report_summary(tone, "tone")["highest"]["key"] == "a"
    )
    assert report_summary([], "tone") == {"total": None, "highest": None}
