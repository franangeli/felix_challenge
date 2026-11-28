import pytest

from newstracker.agent.router import route_question
from newstracker.ontology import load_ontology


@pytest.mark.parametrize(
    "question, route, companies",
    [
        ("What has the news said about AMZN?", "company_digest", ["amazon"]),
        ("What has the news said about Amazon?", "company_digest", ["amazon"]),
        ("news on GOOG", "company_digest", ["alphabet"]),
        ("What has the news said about Alphabet?", "company_digest", ["alphabet"]),
        ("Summarize the latest news about Nvidia this week", "company_digest", ["nvidia"]),
        ("What did the news say about Nvidia export controls?", "free_question", ["nvidia"]),
        ("Compare Walmart and Amazon delivery news", "free_question", ["walmart", "amazon"]),
        ("Which companies had layoffs?", "free_question", []),
        ("Any news on the Amazon rainforest?", "free_question", []),
    ],
)
def test_routes(question, route, companies):
    d = route_question(load_ontology(), question)
    assert d.route == route
    assert sorted(d.companies) == sorted(companies)


@pytest.mark.parametrize(
    "question, days",
    [
        ("news about AMZN today", 1),
        ("AMZN news last 3 days", 3),
        ("NVDA last 2 weeks", 14),
        ("What has the news said about LLY?", 7),
        ("XOM this month", 30),
    ],
)
def test_period(question, days):
    assert route_question(load_ontology(), question).days == days


def test_topic_detection():
    d = route_question(load_ontology(), "What about Eli Lilly earnings and guidance?")
    assert "earnings" in d.topics and d.route == "free_question"


@pytest.mark.parametrize(
    "question, route, companies",
    [
        ("¿Qué dicen las noticias sobre AMZN?", "company_digest", ["amazon"]),
        ("Qué han dicho las noticias sobre Nvidia", "company_digest", ["nvidia"]),
        ("noticias de Walmart esta semana", "company_digest", ["walmart"]),
        ("¿Qué pasa con los controles de exportación de Nvidia?", "free_question", ["nvidia"]),
    ],
)
def test_spanish_questions(question, route, companies):
    d = route_question(load_ontology(), question)
    assert (d.route, d.companies) == (route, companies)
