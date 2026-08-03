from datetime import UTC, datetime
from typing import Any

import pytest
from joblake_collector.contracts import RawVacancyEvent, SourceName
from pydantic import ValidationError


def make_event(**overrides: Any) -> RawVacancyEvent:
    defaults: dict[str, Any] = {
        "source": SourceName.HH,
        "source_id": "134377785",
        "url": "https://hh.ru/vacancy/134377785",
        "fetched_at": datetime.now(UTC),
        "payload": '{"id": "134377785"}',
    }
    return RawVacancyEvent(**{**defaults, **overrides})


def test_valid_envelope_for_each_source():
    for source in SourceName:
        event = make_event(source=source)
        assert event.source is source


def test_source_accepts_raw_string():
    assert make_event(source="habr_career").source is SourceName.HABR_CAREER


def test_naive_fetched_at_rejected():
    with pytest.raises(ValidationError):
        make_event(fetched_at=datetime.now())


def test_empty_source_id_rejected():
    with pytest.raises(ValidationError):
        make_event(source_id="")


def test_empty_payload_rejected():
    with pytest.raises(ValidationError):
        make_event(payload="")


def test_envelope_is_frozen():
    event = make_event()
    with pytest.raises(ValidationError):
        event.source_id = "other"
