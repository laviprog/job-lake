from __future__ import annotations

import json
from typing import TYPE_CHECKING, Any

from bs4 import BeautifulSoup

from joblake_collector.contracts import RawVacancyEvent, SourceName

if TYPE_CHECKING:
    from datetime import datetime


def build_envelope(html: str, url: str, *, fetched_at: datetime) -> RawVacancyEvent:
    """Preserve one vacancy page verbatim in a bronze envelope."""
    parsed = extract_payload(html)

    return RawVacancyEvent(
        source=SourceName.HABR_CAREER,
        source_id=_extract_source_id(parsed, url),
        url=url,
        fetched_at=fetched_at,
        payload=html,
    )


def extract_vacancy_links(html: str) -> list[str]:
    """Extract vacancy hrefs (relative, deduplicated, in page order) from a list page."""
    soup = BeautifulSoup(html, "html.parser")

    links = [
        href
        for a in soup.select('a.vacancy-card__title-link[href^="/vacancies/"]')
        if isinstance(href := a.get("href"), str)
    ]
    return list(dict.fromkeys(links))


def has_next_page(html: str) -> bool:
    """Report whether a list page links to the next one."""
    return BeautifulSoup(html, "html.parser").select_one("a.next_page[href]") is not None


def extract_payload(html: str) -> dict[str, Any]:
    """Pull the embedded JSON documents out of a vacancy page, untouched."""
    soup = BeautifulSoup(html, "html.parser")

    ssr = _script_json(soup, 'script[type="application/json"][data-ssr-state="true"]')
    payload = {
        "jobposting": _script_json(soup, 'script[type="application/ld+json"]'),
        "vacancy": ssr.get("vacancy") or {},
        "company": ssr.get("company") or {},
    }

    if not payload["jobposting"] and not payload["vacancy"]:
        raise ValueError("page has neither JobPosting JSON-LD nor SSR vacancy state")

    return payload


def _script_json(soup: BeautifulSoup, selector: str) -> dict[str, Any]:
    tag = soup.select_one(selector)
    if not tag or not tag.string:
        return {}

    data = json.loads(tag.string)
    return data if isinstance(data, dict) else {}


def _extract_source_id(payload: dict[str, Any], url: str) -> str:
    vacancy_id = (
        payload["vacancy"].get("id")
        or (payload["jobposting"].get("identifier") or {}).get("value")
        or url.rstrip("/").rsplit("/", 1)[-1]
    )

    if not vacancy_id:
        raise ValueError(f"cannot determine vacancy id for {url}")

    return str(vacancy_id)
