from __future__ import annotations

import json
from typing import TYPE_CHECKING

from joblake_collector.contracts import RawVacancyEvent, SourceName

if TYPE_CHECKING:
    from datetime import datetime


def build_envelope(response_text: str, *, fetched_at: datetime) -> RawVacancyEvent:
    """Wrap a raw vacancy-detail response body into a bronze envelope."""
    data = json.loads(response_text)

    vacancy_id = data.get("id")
    if not vacancy_id:
        raise ValueError("HH vacancy response has no 'id'")
    vacancy_id = str(vacancy_id)

    return RawVacancyEvent(
        source=SourceName.HH,
        source_id=vacancy_id,
        url=data.get("alternate_url") or f"https://hh.ru/vacancy/{vacancy_id}",
        fetched_at=fetched_at,
        payload=response_text,
    )
