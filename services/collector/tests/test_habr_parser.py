from datetime import UTC, datetime
from pathlib import Path

import pytest
from joblake_collector.contracts import SourceName
from joblake_collector.sources.habr_career import parser as habr_career

FIXTURES = Path(__file__).parent / "fixtures"
FETCHED_AT = datetime(2026, 7, 10, 12, 0, tzinfo=UTC)
URL = "https://career.habr.com/vacancies/1000149679"

HTML = (FIXTURES / "habr_vacancy_page.html").read_text()


def test_build_envelope_from_page():
    event = habr_career.build_envelope(HTML, URL, fetched_at=FETCHED_AT)

    assert event.source is SourceName.HABR_CAREER
    assert event.source_id == "1000149679"
    assert event.url == URL
    assert event.fetched_at == FETCHED_AT
    assert event.payload == HTML


def test_parser_keeps_subtrees_untouched():
    payload = habr_career.extract_payload(HTML)

    assert set(payload) == {"jobposting", "vacancy", "company"}
    # subtrees are stored as the page carries them: nested shapes, no renaming
    assert payload["jobposting"]["baseSalary"]["value"]["minValue"] == 200000
    assert payload["vacancy"]["salary"]["formatted"] == "от 200 000 до 300 000 ₽"
    assert payload["vacancy"]["skills"] == [{"title": "Python"}, {"title": "PostgreSQL"}]
    assert payload["company"]["href"] == "/companies/example"


def test_bronze_payload_keeps_complete_page():
    event = habr_career.build_envelope(HTML, URL, fetched_at=FETCHED_AT)

    assert "junk-that-must-not-reach-bronze" in event.payload


def test_source_id_falls_back_to_url():
    html = HTML.replace('"id": 1000149679,', "").replace('"value": "1000149679"', '"value": null')

    event = habr_career.build_envelope(html, URL, fetched_at=FETCHED_AT)

    assert event.source_id == "1000149679"


def test_empty_page_rejected():
    with pytest.raises(ValueError, match="neither"):
        habr_career.extract_payload("<html><body>nothing here</body></html>")


LIST_HTML = (FIXTURES / "habr_vacancies_page.html").read_text()


def test_extract_vacancy_links_deduplicates_in_order():
    links = habr_career.extract_vacancy_links(LIST_HTML)

    assert links == ["/vacancies/1000149679", "/vacancies/1000149680"]


def test_has_next_page():
    assert habr_career.has_next_page(LIST_HTML)
    assert not habr_career.has_next_page("<html><body>last page</body></html>")
