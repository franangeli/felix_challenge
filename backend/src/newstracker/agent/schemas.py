"""Data contracts of the agent (also used as FastAPI response models)."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

ToneLabel = Literal["positive", "neutral", "negative", "mixed"]
Route = Literal["company_digest", "free_question", "out_of_scope"]


class Article(BaseModel):
    ref: int = Field(description="Citation number [n] used in the answer")
    article_id: str
    company: str
    title: str | None
    description: str | None
    link: str | None
    source_name: str | None
    pub_date: datetime | None
    tone_label: str
    tone_score: float
    topics: list[str]
    similarity: float | None = None
    source_tier: Literal["own", "major", "mid", "long_tail"] | None = Field(
        default=None,
        description="own = the company's own site; else outlet reach from NewsData source_priority",
    )


class Bullet(BaseModel):
    topic: str = Field(description="Topic slug from the provided list, e.g. earnings, product, regulation")
    text: str = Field(description="One factual sentence supported by the cited articles")
    citations: list[int] = Field(description="Citation numbers [n] of the articles that support the sentence")


class Digest(BaseModel):
    """Structured output requested from the LLM."""

    overview: str = Field(description="Two or three sentences: what the news says overall")
    bullets: list[Bullet] = Field(description="Key points grouped by topic, each with citations")
    tone_rationale: str = Field(description="One sentence explaining the overall tone of the coverage")


class ToneSummary(BaseModel):
    label: ToneLabel
    score: float
    positive: int
    neutral: int
    negative: int


class Usage(BaseModel):
    node: str
    provider: str
    model: str
    input_tokens: int | None = None
    output_tokens: int | None = None
    latency_ms: int


class AskRequest(BaseModel):
    question: str = Field(min_length=2, max_length=500, examples=["What has the news said about AMZN?"])
    lang: Literal["en", "es"] = Field(default="en", description="Language of the answer (UI locale)")


class AskResponse(BaseModel):
    run_id: str | None = None  # trace id in the Agent Studio (ADR 0011)
    question: str
    route: Route
    companies: list[str]
    topics: list[str]
    period_days: int
    answer: str
    bullets: list[Bullet]
    tone: ToneSummary | None
    tone_rationale: str | None
    citations: list[Article]
    filings: int = Field(default=0, description="Fund filings (13F) grouped into one point")
    provider: str
    model: str
    warnings: list[str]
    usage: list[Usage]
