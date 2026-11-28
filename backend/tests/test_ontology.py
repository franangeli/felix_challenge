from newstracker.ontology import load_ontology
from newstracker.ontology.model import MAX_QUERY_CHARS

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
