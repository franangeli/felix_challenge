"""Fund filings (13F) detection, topic tagging and source tiers."""

import pytest

from newstracker.agent.schemas import Article, Digest
from newstracker.agent.summarize import (
    aggregate_tone,
    filings_bullet,
    split_filings,
    tone_focus,
    with_filings,
)
from newstracker.enrich.filings import filing_direction, is_filing
from newstracker.enrich.topics import tag_topics
from newstracker.ontology import load_ontology
from newstracker.stories import source_tier


@pytest.mark.parametrize(
    "title, direction",
    [
        ("Amazon.com, Inc. $AMZN Shares Newly Purchased by StoneRidge PMG Advisors LLC", "buy"),
        ("Lockheed Martin Investment Management Co. Sells 346,610 Shares of Amazon.com, Inc. $AMZN", "sell"),
        ("Amazon.com, Inc. $AMZN Position Boosted by Gryphon Financial Partners LLC", "buy"),
        ("NVIDIA Corporation $NVDA Stock Position Cut by Hourglass Capital LLC", "sell"),
        ("Alphabet Inc. $GOOGL Stock: Resona Asset Management Co. Ltd. Reduces Stake", "sell"),
        ("Papamarkou Wellner Asset Management inc. Acquires New Position in Walmart Inc. $WMT", "buy"),
        ("NVIDIA Corporation $NVDA Position Lessened by Slow Capital Inc.", "sell"),
    ],
)
def test_filing_headlines(title, direction):
    assert is_filing(title)
    assert filing_direction(title) == direction


@pytest.mark.parametrize(
    "title",
    [
        "Insider Selling: Amazon.com (NASDAQ:AMZN) CEO Sells $1,623,646.02 in Stock",
        "Berkshire Hathaway's CEO, Greg Abel, Just Bought $9.6 Billion Worth of 1 of Buffett's Favorite Stocks",
        "NVIDIA agrees to pay $290 million to settle the crypto mining lawsuit",
        "Nvidia Forecast $130 Billion in Revenue and Added $150 Billion to Its Buyback. Should You Buy the Stock?",
        "Amazon shares rise 4% after AWS growth",
    ],
)
def test_news_is_not_a_filing(title):
    assert not is_filing(title)


def test_ownership_forms_are_filings():
    assert is_filing("Form 4 Amazon.com Inc For: 27 November")
    assert not is_filing("Formula 1 team signs Amazon deal")


def test_13f_mention_in_description_is_a_filing():
    assert is_filing(
        "Fund discloses new tech bets", "according to its most recent Form 13F filing with the SEC"
    )


def test_filings_get_only_the_holdings_topic_and_promos_are_not_deals():
    onto = load_ontology()
    assert tag_topics(
        onto,
        "Amazon.com, Inc. $AMZN Shares Sold by M&G PLC",
        "M&G PLC trimmed its stake in the third quarter, according to its 13F filing",
        [],
    ) == ["holdings"]
    promo = tag_topics(
        onto, "Unlocked Google Pixel Phones Black Friday Deals at Best Buy for From $549", None, []
    )
    assert "deals" not in promo and "consumer" in promo
    assert "deals" in tag_topics(onto, "Google eyes expanded SpaceX computing deal, Musk says", None, [])


def _art(ref, title, topics, tone="neutral", score=0.0):
    return Article(
        ref=ref,
        article_id=str(ref),
        company="Amazon",
        title=title,
        description=None,
        link=None,
        source_name="x",
        pub_date=None,
        tone_label=tone,
        tone_score=score,
        topics=topics,
    )


def test_filings_become_one_deterministic_point():
    arts = [
        _art(1, "AWS revenue grows", ["earnings"], "positive", 0.6),
        _art(2, "Amazon.com, Inc. $AMZN Shares Sold by M&G PLC", ["holdings"], "negative", -0.5),
        _art(3, "Amazon.com, Inc. $AMZN Shares Acquired by Vestor Capital LLC", ["holdings"]),
        _art(4, "Amazon.com, Inc. $AMZN Stake Lifted by Consolidated Investment Group LLC", ["holdings"]),
    ]
    news, filings = split_filings(arts)
    assert [a.ref for a in news] == [1] and len(filings) == 3
    b = filings_bullet(filings)
    assert b.topic == "holdings" and b.citations == [2, 3, 4]
    assert "3 fund(s)" in b.text and "2 raised" in b.text and "1 reduced" in b.text
    assert "13F" in filings_bullet(filings, "es").text
    d = with_filings(Digest(overview="o", bullets=[], tone_rationale="r"), filings)
    assert [x.topic for x in d.bullets] == ["holdings"]


def test_tone_focus_names_the_computed_label():
    tone = aggregate_tone(
        [_art(1, "a", ["earnings"], "positive", 0.6), _art(2, "b", ["earnings"], "neutral", 0.0)]
    )
    assert "computed tone: positive" in tone_focus(tone) and "never call it anything else" in tone_focus(tone)
    assert tone_focus(None) == ""


@pytest.mark.parametrize(
    "priority, tier", [(554, "major"), (12_421, "mid"), (149_507, "long_tail"), (None, None)]
)
def test_source_tier(priority, tier):
    assert source_tier(priority) == tier


def test_company_own_site_is_its_own_tier():
    assert source_tier(2915, "Amazon Web Services", "Amazon") == "own"
    assert source_tier(2915, "Cnbc", "Amazon") == "major"
