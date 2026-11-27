from datetime import UTC, datetime

from newstracker.ingest.incremental import decide, parse_pub_date


def item(i, date="2026-11-26 10:00:00"):
    return {"article_id": f"a{i}", "pubDate": date}


def test_all_new_with_next_page_keeps_paging():
    d = decide([item(1), item(2)], set(), "cursor", None)
    assert d.new_ids == ["a1", "a2"] and d.keep_paging


def test_first_seen_article_stops_paging():
    d = decide([item(1), item(2)], {"a2"}, "cursor", None)
    assert d.new_ids == ["a1"] and not d.keep_paging


def test_no_next_page_stops():
    assert not decide([item(1)], set(), None, None).keep_paging


def test_watermark_moves_forward_only():
    old = datetime(2026, 11, 26, 12, tzinfo=UTC)
    d = decide([item(1, "2026-11-26 09:00:00")], set(), None, old)
    assert d.watermark == old
    d = decide([item(1, "2026-11-26 13:00:00")], set(), None, old)
    assert d.watermark == datetime(2026, 11, 26, 13, tzinfo=UTC)


def test_parse_pub_date_formats():
    assert parse_pub_date("2026-11-26 10:00:00").tzinfo is not None
    assert parse_pub_date("garbage") is None
    assert parse_pub_date(None) is None
