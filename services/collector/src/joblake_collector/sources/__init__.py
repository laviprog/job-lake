"""Source registry: builds a ready-to-run source (with its HTTP client) by name."""

from __future__ import annotations

from contextlib import contextmanager
from typing import TYPE_CHECKING

import httpx

from joblake_collector.config import settings
from joblake_collector.sources.base import CollectError, Source, SourceConfigurationError
from joblake_collector.sources.habr_career.source import HabrCareerSource
from joblake_collector.sources.hh.client import HHClient
from joblake_collector.sources.hh.consts import IT_ROLE_IDS
from joblake_collector.sources.hh.source import HHSource

if TYPE_CHECKING:
    from collections.abc import Iterator
    from datetime import datetime

    from joblake_collector.contracts import SourceName

__all__ = [
    "CollectError",
    "Source",
    "SourceConfigurationError",
    "open_source",
]


@contextmanager
def open_source(
    name: SourceName,
    *,
    data_interval_start: datetime | None = None,
    data_interval_end: datetime | None = None,
) -> Iterator[Source]:
    """Build the named source from settings, managing its HTTP client lifecycle."""
    if name == "hh":
        if not settings.HH_API_KEY:
            raise SourceConfigurationError("HH_API_KEY is required to run the hh source")

        with HHClient(
            base_url=settings.HH_BASE_URL,
            user_agent=settings.USER_AGENT,
            api_key=settings.HH_API_KEY,
            max_retries=settings.HH_MAX_RETRIES,
            backoff_seconds=settings.HH_BACKOFF_SECONDS,
        ) as client:
            yield HHSource(
                client,
                role_ids=[int(role["id"]) for role in IT_ROLE_IDS],
                per_page=settings.HH_PER_PAGE,
                period_days=settings.HH_PERIOD_DAYS,
                delay_seconds=settings.HH_REQUEST_DELAY_SECONDS,
                data_interval_start=data_interval_start,
                data_interval_end=data_interval_end,
            )
    else:
        with httpx.Client(
            base_url=settings.HABR_CAREER_BASE_URL,
            headers={"User-Agent": settings.USER_AGENT},
            timeout=20.0,
        ) as client:
            yield HabrCareerSource(
                client,
                delay_seconds=settings.HABR_CAREER_REQUEST_DELAY_SECONDS,
                max_pages=settings.HABR_CAREER_MAX_PAGES,
            )
