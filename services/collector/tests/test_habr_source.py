from pathlib import Path

import httpx
from joblake_collector.contracts import RawVacancyEvent
from joblake_collector.sources.base import CollectError
from joblake_collector.sources.habr_career.source import HabrCareerSource

FIXTURES = Path(__file__).parent / "fixtures"
BASE_URL = "https://career.habr.com"

LIST_HTML = (FIXTURES / "habr_vacancies_page.html").read_text()
VACANCY_HTML = (FIXTURES / "habr_vacancy_page.html").read_text()
NEXT_PAGE_LINK = '<a class="next_page" href="/vacancies?page=2">Следующая</a>'
LAST_LIST_HTML = LIST_HTML.replace(NEXT_PAGE_LINK, "")


def make_source(handler) -> HabrCareerSource:
    """Build a source over a mocked transport — no network involved."""
    client = httpx.Client(base_url=BASE_URL, transport=httpx.MockTransport(handler))
    return HabrCareerSource(client, delay_seconds=0)


def collect(source: HabrCareerSource) -> list[RawVacancyEvent | CollectError]:
    return [item for item in source.fetch()]


def test_fetch_yields_envelope_per_link():
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/vacancies" and request.url.params.get("page"):
            # the second page repeats the same links → crawl stops (no new links)
            return httpx.Response(200, text=LAST_LIST_HTML)
        return httpx.Response(200, text=VACANCY_HTML)

    items = collect(make_source(handler))

    events = [item for item in items if isinstance(item, RawVacancyEvent)]
    assert len(events) == 2  # two unique links on the list page
    assert events[0].url == f"{BASE_URL}/vacancies/1000149679"
    assert events[1].url == f"{BASE_URL}/vacancies/1000149680"


def test_broken_vacancy_page_becomes_error_row():
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/vacancies":
            return httpx.Response(200, text=LAST_LIST_HTML)
        if request.url.path.endswith("1000149680"):
            return httpx.Response(500)
        return httpx.Response(200, text=VACANCY_HTML)

    items = collect(make_source(handler))

    events = [item for item in items if isinstance(item, RawVacancyEvent)]
    errors = [item for item in items if isinstance(item, CollectError)]
    assert len(events) == 1
    assert len(errors) == 1
    assert errors[0].stage == "detail"
    assert errors[0].url == f"{BASE_URL}/vacancies/1000149680"


def test_max_pages_limits_the_crawl():
    pages_requested: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/vacancies":
            pages_requested.append(request.url.params["page"])
            return httpx.Response(200, text=LIST_HTML)  # always advertises a next page
        return httpx.Response(200, text=VACANCY_HTML)

    client = httpx.Client(base_url=BASE_URL, transport=httpx.MockTransport(handler))
    source = HabrCareerSource(client, delay_seconds=0, max_pages=1)
    collect(source)

    assert pages_requested == ["1"]


def test_list_page_failure_raises():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(503)

    source = make_source(handler)
    try:
        collect(source)
    except httpx.HTTPStatusError as exc:
        assert exc.response.status_code == 503
    else:
        raise AssertionError("list failure must raise, not be swallowed")
