# syntax=docker/dockerfile:1.7
# Airflow 3 + the newstracker package in its OWN virtualenv (/opt/newstracker), so Airflow's
# pinned dependencies never clash with ours (spec: Design). DAGs call the `newstracker` CLI.
FROM apache/airflow:3.1.3-python3.12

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
RUN --mount=type=cache,target=/root/.cache/uv uv sync --frozen --no-dev \
    && /opt/newstracker/bin/python -c "from fastembed import TextEmbedding; TextEmbedding('BAAI/bge-small-en-v1.5', cache_dir='/opt/models')" \
    && chmod -R a+rX /opt/models /opt/newstracker \
    && ln -s /opt/newstracker/bin/newstracker /usr/local/bin/newstracker

# Directory for the simple-auth password file (named volume inherits this ownership).
RUN mkdir -p /opt/airflow/auth && chown airflow:0 /opt/airflow/auth && chmod 770 /opt/airflow/auth

USER airflow
WORKDIR /opt/airflow
