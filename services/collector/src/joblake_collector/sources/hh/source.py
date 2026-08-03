from __future__ import annotations

import time
from datetime import UTC, datetime
from typing import TYPE_CHECKING

from joblake_collector.contracts import RawVacancyEvent, SourceName
from joblake_collector.log_config import get_log
from joblake_collector.sources.base import CollectError
from joblake_collector.sources.hh import envelope

if TYPE_CHECKING:
    from collections.abc import Iterator, Sequence

    from joblake_collector.sources.hh.client import HHClient

log = get_log(__name__)


class HHSource:
    """Fetches vacancies from the HH API and wraps them into bronze envelopes."""

    name = SourceName.HH

    def __init__(
        self,
        client: HHClient,
        *,
        role_ids: Sequence[int],
        per_page: int,
        period_days: int,
        delay_seconds: float,
        data_interval_start: datetime | None = None,
        data_interval_end: datetime | None = None,
    ):
        self._client = client
        self._role_ids = role_ids
        self._per_page = per_page
        self._period_days = period_days
        self._delay = delay_seconds
        self._data_interval_start = data_interval_start
        self._data_interval_end = data_interval_end

    def fetch(self) -> Iterator[RawVacancyEvent | CollectError]:
        """Yield an envelope per vacancy; item-level failures become CollectError."""
        seen: set[str] = set()

        for role_id in self._role_ids:
            yield from self._fetch_role(role_id, seen)

        log.info("hh.fetch.done", vacancies=len(seen))

    def _fetch_role(self, role_id: int, seen: set[str]) -> Iterator[RawVacancyEvent | CollectError]:
        """Walk every list page of one professional role and fetch vacancy details."""
        page = 0

        while True:
            listing = self._client.get_vacancies(
                page=page,
                per_page=self._per_page,
                period=self._period_days if self._data_interval_start is None else None,
                order_by="publication_time",
                professional_role=role_id,
                date_from=self._data_interval_start,
                date_to=self._data_interval_end,
            )
            log.info("hh.list.page", role_id=role_id, page=page, found=listing.found)

            for item in listing.items:
                vacancy_id = str(item.get("id") or "")
                if not vacancy_id or vacancy_id in seen:
                    continue
                seen.add(vacancy_id)

                time.sleep(self._delay)
                yield self._fetch_detail(vacancy_id)

            if page >= listing.pages - 1:
                break
            page += 1
            time.sleep(self._delay)

    def _fetch_detail(self, vacancy_id: str) -> RawVacancyEvent | CollectError:
        """Fetch one vacancy detail and wrap it; any per-item failure becomes an error row."""
        url = f"/vacancies/{vacancy_id}"
        try:
            body = self._client.get_vacancy(vacancy_id)
            return envelope.build_envelope(body, fetched_at=datetime.now(UTC))
        except Exception as exc:
            log.warning("hh.detail.failed", vacancy_id=vacancy_id, error=str(exc))
            return CollectError(
                source=self.name,
                url=url,
                stage="detail",
                error=f"{type(exc).__name__}: {exc}",
            )
