FROM ghcr.io/astral-sh/uv:python3.13-trixie-slim

WORKDIR /app

ENV PATH="/app/.venv/bin:$PATH" \
    UV_LINK_MODE=copy \
    PYTHONUNBUFFERED=1

# dependency layer: workspace manifests only, cached until dependencies change
COPY pyproject.toml uv.lock ./
COPY services/collector/pyproject.toml services/collector/
COPY pipeline/pyproject.toml pipeline/

RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync \
        --frozen \
        --no-dev \
        --no-install-workspace \
        --package joblake-collector

# source layer
COPY services/collector/ services/collector/
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync \
        --frozen \
        --no-dev \
        --package joblake-collector

# Run the collector with least privileges.
RUN useradd --system --no-create-home collector
USER collector

# no default source: the orchestrator picks one via `command="run --source hh|habr_career"`
ENTRYPOINT ["collector"]
CMD ["--help"]
