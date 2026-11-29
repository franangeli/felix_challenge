# syntax=docker/dockerfile:1.7
# uv is mounted only while building: it is not shipped in the image.
FROM ghcr.io/astral-sh/uv:0.5.11 AS uv

FROM python:3.12-slim AS base
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PROJECT_ENVIRONMENT=/opt/venv \
    PATH=/opt/venv/bin:$PATH
WORKDIR /app
COPY pyproject.toml uv.lock README.md ./
RUN --mount=from=uv,source=/uv,target=/bin/uv --mount=type=cache,target=/root/.cache/uv uv sync --frozen --no-dev --extra api --no-install-project
COPY src ./src
RUN --mount=from=uv,source=/uv,target=/bin/uv --mount=type=cache,target=/root/.cache/uv uv sync --frozen --no-dev --extra api
# Bake the local embedding model into the image (ADR 0006): no download at runtime.
ENV FASTEMBED_CACHE_PATH=/opt/models
RUN python -c "from fastembed import TextEmbedding; TextEmbedding('BAAI/bge-small-en-v1.5', cache_dir='/opt/models')" \
    && chmod -R a+rX /opt/models

FROM base AS test
RUN --mount=from=uv,source=/uv,target=/bin/uv --mount=type=cache,target=/root/.cache/uv uv sync --frozen --all-extras
COPY tests ./tests
CMD ["pytest", "-q"]

FROM base AS runtime
RUN useradd --create-home --uid 10001 app
USER app
CMD ["newstracker", "--help"]
