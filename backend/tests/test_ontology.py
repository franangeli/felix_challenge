import copy
from importlib import resources

import pytest
import yaml

from newstracker.ontology import load_ontology
from newstracker.ontology.model import MAX_QUERY_CHARS, parse_ontology

EXPECTED_TICKERS = {"NVDA", "BRK.B", "GOOGL", "GOOG", "LLY", "AMZN", "GE", "WMT", "XOM", "NEE", "LIN", "WELL"}


def test_all_challenge_tickers_present():
    onto = load_ontology()
    assert {t for c in onto.companies for t in c.tickers} == EXPECTED_TICKERS
    assert len(onto.companies) == 11


def test_alphabet_share_classes_are_one_company():
    onto = load_ontology()
    assert onto.company_by_ticker("GOOGL") is onto.company_by_ticker("goog")


def test_queries_fit_free_plan_limit():
    for g in load_ontology().query_groups.values():
        assert len(g.query) <= MAX_QUERY_CHARS, g.slug


def test_low_volume_groups_share_requests():
    onto = load_ontology()
    for slug, g in onto.query_groups.items():
        n = len(onto.companies_in_group(slug))
        assert n >= 1
        if g.volume == "high":
            assert n == 1, slug


def _raw():
    text = (resources.files("newstracker.ontology") / "companies.yaml").read_text(encoding="utf-8")
    return yaml.safe_load(text)


def test_every_ticker_is_a_strong_term():
    for c in load_ontology().companies:
        assert set(c.tickers) <= set(c.strong), c.slug


def test_ticker_missing_from_strong_is_rejected():
    raw = copy.deepcopy(_raw())
    raw["companies"][0]["strong"] = [
        t for t in raw["companies"][0]["strong"] if t not in raw["companies"][0]["tickers"]
    ]
    with pytest.raises(ValueError, match="ticker .* not in strong"):
        parse_ontology(raw)


def test_term_in_two_lists_is_rejected():
    raw = copy.deepcopy(_raw())
    c = raw["companies"][0]
    c["weak"] = [*c.get("weak", []), c["aliases"][0]]
    with pytest.raises(ValueError, match="in more than one list"):
        parse_ontology(raw)


def test_search_field_follows_volume():
    for slug, g in load_ontology().query_groups.items():
        assert g.field == ("title" if g.volume == "high" else "meta"), slug


def test_queries_avoid_bare_weak_terms():
    """ADR 0009: queries use unambiguous forms ("Alphabet Inc", not Alphabet)."""
    onto = load_ontology()
    for slug, g in onto.query_groups.items():
        parts = {p.strip().strip('"').casefold() for p in g.query.split(" OR ")}
        weak = {w.casefold() for c in onto.companies_in_group(slug) for w in c.weak}
        assert not parts & weak, (slug, parts & weak)
