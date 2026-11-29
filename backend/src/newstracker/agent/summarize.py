"""Summaries: LLM with structured output, or an extractive fallback that needs no key.

Tone is always computed from the per-article tones stored in gold (deterministic, comparable
across providers); the LLM only explains it.
"""

from __future__ import annotations

import re
from collections import Counter, defaultdict
from importlib import resources

from newstracker.agent.schemas import Article, Bullet, Digest, ToneSummary
from newstracker.enrich.filings import HOLDINGS_TOPIC, filing_direction
from newstracker.ontology.model import Ontology

PROMPT_VERSION = "summarize_v1"  # seed file name in prompts/
PROMPT_LABEL = "summarize@v1"  # same format as the registry labels (agent.registry)
MIXED_SHARE = 0.3
FILING_EXAMPLES = 3


def split_filings(articles: list[Article]) -> tuple[list[Article], list[Article]]:
    """(news, fund filings). Filings are summarized deterministically in one point, not by the LLM."""
    news = [a for a in articles if HOLDINGS_TOPIC not in a.topics]
    filings = [a for a in articles if HOLDINGS_TOPIC in a.topics]
    return news, filings


def filings_bullet(filings: list[Article], lang: str = "en") -> Bullet | None:
    """One point for all 13F position changes: how many, how many up and down, citing a few examples."""
    if not filings:
        return None
    directions = Counter(filing_direction(a.title) for a in filings)
    n, up, down = len(filings), directions.get("buy", 0), directions.get("sell", 0)
    if lang == "es":
        text = (
            f"{n} fondo(s) reportaron cambios de posición (formularios 13F): {up} aumentaron o abrieron "
            f"posiciones y {down} las redujeron. Son movimientos de cartera habituales, no noticias de la empresa."
        )
    else:
        text = (
            f"{n} fund(s) reported position changes (13F filings): {up} raised or opened stakes and "
            f"{down} reduced them. These are routine portfolio moves, not company news."
        )
    return Bullet(topic=HOLDINGS_TOPIC, text=text, citations=[a.ref for a in filings[:FILING_EXAMPLES]])


def with_filings(digest: Digest, filings: list[Article], lang: str = "en") -> Digest:
    """Append the filings point (replacing any the model wrote itself)."""
    bullet = filings_bullet(filings, lang)
    if bullet is None:
        return digest
    kept = [b for b in digest.bullets if b.topic != HOLDINGS_TOPIC]
    return digest.model_copy(update={"bullets": [*kept, bullet]})


# Appended to the focus line (present in every prompt version): the model picks bullet topics itself.
TOPIC_GUIDE = (
    "; topic guide: deals = M&A, partnerships and investments between companies (never shopping discounts); "
    "consumer = sales events, promotions and shoppers"
)


def tone_focus(tone: ToneSummary | None) -> str:
    """Tells the model the computed tone so tone_rationale explains it instead of contradicting it."""
    if tone is None:
        return ""
    return (
        f"; computed tone: {tone.label} ({tone.score:+.2f}; {tone.positive} positive, {tone.neutral} neutral, "
        f"{tone.negative} negative). tone_rationale must explain why the coverage is {tone.label}; "
        "never call it anything else"
    )


# "[1]", "[1, 2]", "[1][2]" left in the text by the model; the UI renders citations as chips.
_MARKERS = re.compile(r"\s*(?:\[\d+(?:\s*,\s*\d+)*\])+")


def strip_markers(text: str) -> str:
    return _MARKERS.sub("", text).strip()


def clean_digest(d: Digest) -> Digest:
    """Remove inline citation markers; the structured citations stay on each bullet."""
    return d.model_copy(
        update={
            "overview": strip_markers(d.overview),
            "tone_rationale": strip_markers(d.tone_rationale),
            "bullets": [b.model_copy(update={"text": strip_markers(b.text)}) for b in d.bullets],
        }
    )


def aggregate_tone(articles: list[Article]) -> ToneSummary | None:
    if not articles:
        return None
    counts = Counter(a.tone_label for a in articles)
    score = round(sum(a.tone_score for a in articles) / len(articles), 3)
    pos, neg = counts.get("positive", 0), counts.get("negative", 0)
    n = len(articles)
    if pos / n >= MIXED_SHARE and neg / n >= MIXED_SHARE:
        label = "mixed"
    elif score >= 0.05:
        label = "positive"
    elif score <= -0.05:
        label = "negative"
    else:
        label = "neutral"
    return ToneSummary(label=label, score=score, positive=pos, neutral=counts.get("neutral", 0), negative=neg)


# Descriptions sometimes hold a whole blog post; the lede is enough to summarize and keeps prompts small.
PROMPT_DESCRIPTION_CHARS = 400


def _fmt_article(a: Article) -> str:
    date = a.pub_date.strftime("%Y-%m-%d") if a.pub_date else "unknown date"
    text = (a.description or "").strip()
    if len(text) > PROMPT_DESCRIPTION_CHARS:
        text = text[:PROMPT_DESCRIPTION_CHARS].rsplit(" ", 1)[0] + "…"
    desc = f" — {text}" if text else ""
    return (
        f"[{a.ref}] ({date}, {a.source_name or 'unknown source'}, company: {a.company}, "
        f"tone: {a.tone_label}, topics: {', '.join(a.topics)}) {a.title}{desc}"
    )


def build_prompt(
    question: str,
    focus: str,
    articles: list[Article],
    onto: Ontology,
    feedback: str = "",
    template: str | None = None,
    lang: str = "en",
) -> str:
    """`template` is the active prompt from the registry (ADR 0011); the file is the v1 seed."""
    if template is None:
        template = (resources.files("newstracker.agent") / "prompts" / f"{PROMPT_VERSION}.md").read_text(
            "utf-8"
        )
    topics = ", ".join([t.slug for t in onto.topics] + ["other"])
    fb = f"\nYour previous answer had problems, fix them: {feedback}\n" if feedback else ""
    prompt = template.format(
        topics=topics,
        feedback=fb,
        question=question,
        focus=focus,
        articles="\n".join(_fmt_article(a) for a in articles),
    )
    if lang == "es":  # UI locale (ADR 0010); said first and last so long article lists do not bury it
        prompt = (
            "IMPORTANT: write your whole answer in Spanish (neutral Latin American), although the articles are in "
            "English.\n\n"
            + prompt
            + "\n\nWrite the overview, every bullet text and tone_rationale in Spanish (neutral Latin American). "
            "Keep topic slugs, citation numbers and company names unchanged."
        )
    return prompt


def extractive_digest(
    articles: list[Article], onto: Ontology, max_bullets: int = 8, lang: str = "en"
) -> Digest:
    """Keyless summary: the most recent headlines per topic, each citing its article."""
    names = {t.slug: t.name for t in onto.topics}
    by_topic: dict[str, list[Article]] = defaultdict(list)
    for a in articles:
        by_topic[a.topics[0] if a.topics else "other"].append(a)
    ranked = sorted(by_topic.items(), key=lambda kv: -len(kv[1]))
    bullets: list[Bullet] = []
    while len(bullets) < max_bullets and any(items for _, items in ranked):
        for topic, items in ranked:
            if items and len(bullets) < max_bullets:
                a = items.pop(0)
                bullets.append(Bullet(topic=topic, text=a.title or "(untitled)", citations=[a.ref]))
    tone = aggregate_tone(articles)
    companies = sorted({a.company for a in articles})
    top_topics = [names.get(t, t) for t, _ in Counter(t for a in articles for t in a.topics).most_common(3)]
    if lang == "es":
        tone_es = {"positive": "positivo", "negative": "negativo", "neutral": "neutral", "mixed": "mixto"}
        overview = (
            f"{len(articles)} noticia(s) reciente(s) sobre {', '.join(companies)}. "
            f"Temas principales: {', '.join(top_topics)}. Tono general: {tone_es.get(tone.label, tone.label) if tone else 'n/d'}."
        )
        rationale = (
            f"{tone.positive} positiva(s), {tone.neutral} neutral(es) y {tone.negative} negativa(s)."
            if tone
            else "Sin noticias."
        )
    else:
        overview = (
            f"{len(articles)} recent article(s) about {', '.join(companies)}. "
            f"Main themes: {', '.join(top_topics)}. Overall tone: {tone.label if tone else 'n/a'}."
        )
        rationale = (
            f"{tone.positive} positive, {tone.neutral} neutral and {tone.negative} negative article(s)."
            if tone
            else "No articles."
        )
    return Digest(overview=overview, bullets=bullets, tone_rationale=rationale)
