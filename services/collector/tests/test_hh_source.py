import json
from pathlib import Path

from joblake_collector.contracts import RawVacancyEvent
from joblake_collector.sources.base import CollectError
from joblake_collector.sources.hh.schema import HHVacanciesPage
from joblake_collector.sources.hh.source import HHSource

FIXTURES = Path(__file__).parent / "fixtures"

DETAIL_134377785 = (FIXTURES / "hh_vacancy_detail_134377785.json").read_text()
DETAIL_135071051 = (FIXTURES / "hh_vacancy_detail_135071051.json").read_text()


class StubHHClient:
    """In-memory HHClient replacement: pages and details fed from fixtures."""

    def __init__(self, pages: dict[int, list[dict]], details: dict[str, str]):
        self._pages = pages
        self._details = details

    def get_vacancies(self, page: int = 0, **_) -> HHVacanciesPage:
        items = self._pages[page]
        return HHVacanciesPage(
            items=items, found=len(items), pages=len(self._pages), page=page, per_page=len(items)
        )

    def get_vacancy(self, vacancy_id: str) -> str:
        try:
            return self._details[vacancy_id]
        except KeyError:
            raise RuntimeError(f"detail fetch failed for {vacancy_id}") from None


def make_source(client, role_ids=(96,)) -> HHSource:
    return HHSource(client, role_ids=list(role_ids), per_page=100, period_days=1, delay_seconds=0)


def collect(source: HHSource) -> list[RawVacancyEvent | CollectError]:
    return [item for item in source.fetch()]


def test_fetch_walks_pages_and_yields_envelopes():
    client = StubHHClient(
        pages={0: [{"id": "134377785"}], 1: [{"id": "135071051"}]},
        details={"134377785": DETAIL_134377785, "135071051": DETAIL_135071051},
    )

    items = collect(make_source(client))

    events = [item for item in items if isinstance(item, RawVacancyEvent)]
    assert len(events) == len(items) == 2
    assert [event.source_id for event in events] == ["134377785", "135071051"]
    assert events[0].payload == DETAIL_134377785


def test_same_vacancy_in_two_roles_collected_once():
    client = StubHHClient(
        pages={0: [{"id": "134377785"}]},
        details={"134377785": DETAIL_134377785},
    )

    items = collect(make_source(client, role_ids=(96, 165)))

    assert len(items) == 1


def test_failed_detail_becomes_error_row_and_run_continues():
    client = StubHHClient(
        pages={0: [{"id": "134377785"}, {"id": "666"}]},
        details={"134377785": DETAIL_134377785},
    )

    items = collect(make_source(client))

    events = [item for item in items if isinstance(item, RawVacancyEvent)]
    errors = [item for item in items if isinstance(item, CollectError)]
    assert len(events) == 1
    assert len(errors) == 1
    assert errors[0].stage == "detail"
    assert "666" in (errors[0].url or "")


def test_list_item_without_id_is_skipped():
    client = StubHHClient(
        pages={0: [{"name": "no id"}, {"id": "134377785"}]},
        details={"134377785": DETAIL_134377785},
    )

    items = collect(make_source(client))

    assert len(items) == 1
    assert isinstance(items[0], RawVacancyEvent)


def test_detail_payload_round_trips():
    client = StubHHClient(
        pages={0: [{"id": "135071051"}]},
        details={"135071051": DETAIL_135071051},
    )

    (event,) = collect(make_source(client))

    assert isinstance(event, RawVacancyEvent)
    assert json.loads(event.payload) == json.loads(DETAIL_135071051)
