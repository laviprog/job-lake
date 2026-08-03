import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import httpx
import pytest
import respx
from joblake_collector.sources.hh.client import HHClient

FIXTURES = Path(__file__).parent / "fixtures"
BASE_URL = "https://api.hh.ru"

LIST_BODY = (FIXTURES / "hh_vacancies_page.json").read_text()
DETAIL_BODY = (FIXTURES / "hh_vacancy_detail_134377785.json").read_text()


def make_client(**overrides: Any) -> HHClient:
    defaults: dict[str, Any] = {
        "base_url": BASE_URL,
        "user_agent": "JobLake/test",
        "api_key": "test-token",
        "max_retries": 3,
        "backoff_seconds": 0,  # keep retry tests instant
    }
    return HHClient(**{**defaults, **overrides})


@respx.mock
def test_get_vacancy_returns_body_verbatim_and_sends_headers():
    route = respx.get(f"{BASE_URL}/vacancies/134377785").respond(200, text=DETAIL_BODY)

    with make_client() as client:
        body = client.get_vacancy("134377785")

    assert body == DETAIL_BODY
    request = route.calls.last.request
    assert request.headers["Authorization"] == "Bearer test-token"
    assert request.headers["HH-User-Agent"] == "JobLake/test"


@respx.mock
def test_get_vacancies_sends_only_set_params():
    route = respx.get(f"{BASE_URL}/vacancies").respond(200, text=LIST_BODY)

    with make_client() as client:
        page = client.get_vacancies(page=0, per_page=10, professional_role=96)

    assert page.per_page == 10
    assert page.items[0] == json.loads(LIST_BODY)["items"][0]
    params = route.calls.last.request.url.params
    assert dict(params) == {"page": "0", "per_page": "10", "professional_role": "96"}


@respx.mock
def test_get_vacancies_sends_explicit_time_interval():
    route = respx.get(f"{BASE_URL}/vacancies").respond(200, text=LIST_BODY)
    start = datetime(2026, 7, 10, tzinfo=UTC)
    end = datetime(2026, 7, 11, tzinfo=UTC)

    with make_client() as client:
        client.get_vacancies(date_from=start, date_to=end)

    params = route.calls.last.request.url.params
    assert params["date_from"] == start.isoformat()
    assert params["date_to"] == end.isoformat()


@respx.mock
def test_retries_on_transient_errors_then_succeeds():
    route = respx.get(f"{BASE_URL}/vacancies/1")
    route.side_effect = [httpx.Response(503), httpx.Response(429), httpx.Response(200, text="{}")]

    with make_client() as client:
        assert client.get_vacancy("1") == "{}"

    assert route.call_count == 3


@respx.mock
def test_gives_up_after_max_retries():
    route = respx.get(f"{BASE_URL}/vacancies/1").respond(503)

    with make_client(max_retries=2) as client, pytest.raises(httpx.HTTPStatusError):
        client.get_vacancy("1")

    assert route.call_count == 2


@respx.mock
def test_client_errors_are_not_retried():
    route = respx.get(f"{BASE_URL}/vacancies/404").respond(404)

    with make_client() as client, pytest.raises(httpx.HTTPStatusError):
        client.get_vacancy("404")

    assert route.call_count == 1
