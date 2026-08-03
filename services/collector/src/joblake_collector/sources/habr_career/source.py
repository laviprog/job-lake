from __future__ import annotations

import time
from datetime import UTC, datetime
from typing import TYPE_CHECKING
from urllib.parse import urljoin

from joblake_collector.contracts import RawVacancyEvent, SourceName
from joblake_collector.log_config import get_log
from joblake_collector.sources.base import CollectError
from joblake_collector.sources.habr_career import parser

if TYPE_CHECKING:
    from collections.abc import Iterator

    import httpx

log = get_log(__name__)


class HabrCareerSource:
    """Scrapes vacancies from Habr Career and wraps them into bronze envelopes."""

    name = SourceName.HABR_CAREER

    def __init__(
        self,
        client: httpx.Client,
        *,
        delay_seconds: float,
        max_pages: int | None = None,
    ):
        self._client = client
        self._delay = delay_seconds
        self._max_pages = max_pages

    def fetch(self) -> Iterator[RawVacancyEvent | CollectError]:
        """Yield an envelope per vacancy; item-level failures become CollectError."""
        links = self._collect_links()

        for link in links:
            url = urljoin(str(self._client.base_url), link)
            yield self._fetch_vacancy(url)
            time.sleep(self._delay)

        log.info("habr.fetch.done", vacancies=len(links))

    def _collect_links(self) -> list[str]:
        """Walk the list pages and return every vacancy href found, deduplicated."""
        links: list[str] = []
        seen: set[str] = set()
        page = 1

        while True:
            response = self._client.get(
                "/vacancies", params={"type": "all", "sort": "date", "page": page}
            )
            response.raise_for_status()
            html = response.text

            new_links = [link for link in parser.extract_vacancy_links(html) if link not in seen]
            seen.update(new_links)
            links.extend(new_links)
            log.info("habr.list.page", page=page, new_links=len(new_links), total=len(links))

            if not new_links:
                break
            if self._max_pages and page >= self._max_pages:
                break
            if not parser.has_next_page(html):
                break

            page += 1
            time.sleep(self._delay)

        return links

    def _fetch_vacancy(self, url: str) -> RawVacancyEvent | CollectError:
        """Fetch one vacancy page and wrap it; any per-item failure becomes an error row."""
        try:
            response = self._client.get(url)
            response.raise_for_status()
            return parser.build_envelope(response.text, url, fetched_at=datetime.now(UTC))
        except Exception as exc:
            log.warning("habr.vacancy.failed", url=url, error=str(exc))
            return CollectError(
                source=self.name,
                url=url,
                stage="detail",
                error=f"{type(exc).__name__}: {exc}",
            )
