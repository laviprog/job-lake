# build context is the repository root (see docker-compose.yml)
FROM ghcr.io/astral-sh/uv:python3.14-trixie-slim

WORKDIR /app

# dependency layer: workspace manifests only, cached until dependencies change
COPY pyproject.toml uv.lock ./
COPY services/agent/pyproject.toml services/agent/
COPY services/collector/pyproject.toml services/collector/
COPY services/dashboard/pyproject.toml services/dashboard/
COPY pipeline/pyproject.toml pipeline/
# uncomment when libs become workspace members
# COPY libs/common/pyproject.toml libs/common/
# COPY libs/contracts/pyproject.toml libs/contracts/
RUN uv sync --frozen --no-dev --no-install-workspace --package collector

# source layer
COPY libs/ libs/
COPY services/collector/ services/collector/
RUN uv sync --frozen --no-dev --package collector

ENV PATH="/app/.venv/bin:$PATH" \
    PYTHONUNBUFFERED=1

WORKDIR /app/services/collector

CMD ["python", "-m", "src.main"]
