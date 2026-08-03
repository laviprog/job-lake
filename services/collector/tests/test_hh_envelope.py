import json
from datetime import UTC, datetime
from pathlib import Path

import pytest
from joblake_collector.contracts import SourceName
from joblake_collector.sources.hh import envelope as hh
from joblake_collector.sources.hh.schema import HHVacanciesPage

FIXTURES = Path(__file__).parent / "fixtures"
FETCHED_AT = datetime(2026, 7, 10, 12, 0, tzinfo=UTC)


def test_build_envelope_from_detail_response():
    text = (FIXTURES / "hh_vacancy_detail_134377785.json").read_text()

    event = hh.build_envelope(text, fetched_at=FETCHED_AT)

    assert event.source is SourceName.HH
    assert event.source_id == "134377785"
    assert event.url == "https://hh.ru/vacancy/134377785"
    assert event.fetched_at == FETCHED_AT
    # payload is the response body byte-for-byte, nothing dropped or reshaped
    assert event.payload == text


def test_build_envelope_keeps_all_fields_readable():
    text = (FIXTURES / "hh_vacancy_detail_135071051.json").read_text()

    event = hh.build_envelope(text, fetched_at=FETCHED_AT)

    payload = json.loads(event.payload)
    assert payload == json.loads(text)
    # fields the collector itself never looks at survive untouched
    assert "key_skills" in payload
    assert "description" in payload


def test_build_envelope_requires_id():
    with pytest.raises(ValueError, match="no 'id'"):
        hh.build_envelope('{"name": "no id here"}', fetched_at=FETCHED_AT)


def test_vacancies_page_keeps_items_raw():
    text = (FIXTURES / "hh_vacancies_page.json").read_text()

    page = HHVacanciesPage.model_validate_json(text)

    assert page.per_page == 10
    assert len(page.items) == 10
    # items are untyped dicts: no field of the source response is lost
    assert page.items[0] == json.loads(text)["items"][0]
