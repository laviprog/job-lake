# joblake-common

Shared, business-logic-free building blocks for every JobLake service:

- `BaseAppSettings` — a `pydantic-settings` base with `ENV` / `LOG_LEVEL`; services subclass it.
- `configure_logging` / `get_logger` — structlog setup (JSON in prod, console in dev).

```python
from joblake_common import BaseAppSettings, configure_logging, get_logger


class Settings(BaseAppSettings):
    POSTGRES_HOST: str
    # ... service-specific fields


settings = Settings()
configure_logging("collector", settings)

log = get_logger()
log.info("started", run_id="abc123")
```
