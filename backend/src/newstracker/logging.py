"""Structured logging: one JSON object per line on stdout, collected by Alloy into Loki."""

from __future__ import annotations

import logging
import re
import sys

import structlog

_SECRET_PATTERNS = [
    re.compile(r"(apikey=)[^&\s]+", re.IGNORECASE),
    re.compile(r"(X-ACCESS-KEY['\"]?\s*[:=]\s*['\"]?)[^'\"\s,}]+", re.IGNORECASE),
    re.compile(r"(sk-[A-Za-z0-9_-]{4})[A-Za-z0-9_-]+"),
]


def mask_secrets(value: str) -> str:
    for pattern in _SECRET_PATTERNS:
        value = pattern.sub(r"\1***", value)
    return value


def _mask_processor(_logger, _name, event_dict):
    for key, val in list(event_dict.items()):
        if isinstance(val, str):
            event_dict[key] = mask_secrets(val)
    return event_dict


def configure_logging(service: str, level: str = "INFO", fmt: str = "json") -> None:
    logging.basicConfig(format="%(message)s", stream=sys.stdout, level=level)
    for noisy in ("alembic", "httpx", "httpcore"):  # their INFO lines are plain text noise in JSON logs
        logging.getLogger(noisy).setLevel(logging.WARNING)
    renderer = (
        structlog.processors.JSONRenderer() if fmt == "json" else structlog.dev.ConsoleRenderer(colors=False)
    )
    structlog.configure(
        processors=[
            structlog.contextvars.merge_contextvars,
            structlog.processors.add_log_level,
            structlog.processors.TimeStamper(fmt="iso", utc=True),
            structlog.processors.StackInfoRenderer(),
            structlog.processors.format_exc_info,
            _mask_processor,
            renderer,
        ],
        wrapper_class=structlog.make_filtering_bound_logger(logging.getLevelName(level)),
        logger_factory=structlog.PrintLoggerFactory(file=sys.stdout),
        cache_logger_on_first_use=True,
    )
    structlog.contextvars.bind_contextvars(service=service)


def get_logger(name: str | None = None):
    return structlog.get_logger(name)
