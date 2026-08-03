# build context is the repository root (see docker-compose.yml)
FROM ghcr.io/astral-sh/uv:python3.13-trixie-slim

WORKDIR /app

# dependency layer: workspace manifests only, cached until dependencies change
COPY pyproject.toml uv.lock ./
COPY services/agent/pyproject.toml services/agent/
COPY services/collector/pyproject.toml services/collector/
COPY services/dashboard/pyproject.toml services/dashboard/
COPY pipeline/pyproject.toml pipeline/
COPY libs/common/pyproject.toml libs/common/

RUN uv sync --frozen --no-dev --no-install-workspace --package joblake-collector

# source layer
COPY libs/ libs/
COPY services/collector/ services/collector/
RUN uv sync --frozen --no-dev --package joblake-collector

ENV PATH="/app/.venv/bin:$PATH" \
    PYTHONUNBUFFERED=1

# non-root runtime (one-shot task container, no writes to /app)
RUN useradd --system --uid 1000 collector && chown -R collector:collector /app
USER collector

# no default source: the orchestrator picks one via `command="run --source hh|habr_career"`
ENTRYPOINT ["collector"]
CMD ["--help"]
