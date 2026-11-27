# syntax=docker/dockerfile:1.7
# Lightweight Airflow: the `slim` image (core Airflow, no bundled providers) + only what we use:
#   - psycopg2 for the metadata DB in Postgres
#   - the newstracker PIPELINE (no agent/API extras) in its own virtualenv, so Airflow's pinned
#     dependencies never clash with ours. DAGs call the `newstracker` CLI.
FROM apache/airflow:slim-3.1.3-python3.12

USER root
COPY --from=ghcr.io/astral-sh/uv:0.5.11 /uv /usr/local/bin/uv
ENV UV_PROJECT_ENVIRONMENT=/opt/newstracker \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON=/usr/python/bin/python3.12 \
    FASTEMBED_CACHE_PATH=/opt/models
WORKDIR /opt/newstracker-src
COPY backend/pyproject.toml backend/uv.lock backend/README.md ./
RUN --mount=type=cache,target=/root/.cache/uv uv sync --frozen --no-dev --no-install-project
COPY backend/src ./src
RUN --mount=type=cache,target=/root/.cache/uv uv sync --frozen --no-dev --no-editable \
    && /opt/newstracker/bin/python -c "from fastembed import TextEmbedding; TextEmbedding('BAAI/bge-small-en-v1.5', cache_dir='/opt/models')" \
    && rm -rf /opt/newstracker-src/src \
    && chmod -R a+rX /opt/models /opt/newstracker \
    && ln -s /opt/newstracker/bin/newstracker /usr/local/bin/newstracker \
    && mkdir -p /opt/airflow/auth && chown airflow:0 /opt/airflow/auth && chmod 770 /opt/airflow/auth

USER airflow
WORKDIR /opt/airflow
# Metadata DB drivers (psycopg2 + asyncpg for the async API server): the slim image ships none.
RUN pip install --no-cache-dir "apache-airflow[postgres]==3.1.3" \
    --constraint "https://raw.githubusercontent.com/apache/airflow/constraints-3.1.3/constraints-3.12.txt"
