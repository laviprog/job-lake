from contextlib import contextmanager
from datetime import UTC, datetime
from unittest.mock import MagicMock

import pytest
from joblake_collector import runner
from joblake_collector.contracts import RawVacancyEvent, RunStatus, SourceName
from joblake_collector.sources.base import CollectError, SourceConfigurationError

EVENT = RawVacancyEvent(
    source=SourceName.HH,
    source_id="1",
    url="https://hh.ru/vacancy/1",
    fetched_at=datetime(2026, 7, 10, 12, 0, tzinfo=UTC),
    payload='{"id": "1"}',
)
ERROR = CollectError(source=SourceName.HH, url="/vacancies/2", stage="detail", error="500")


class FakeSource:
    """Source stub yielding a scripted sequence; an exception item is raised mid-stream."""

    name = SourceName.HH

    def __init__(self, items):
        self._items = items

    def fetch(self):
        for item in self._items:
            if isinstance(item, Exception):
                raise item
            yield item


def patch_runner(monkeypatch, items) -> MagicMock:
    """Replace the registry and the bronze layer; return the writer mock."""

    @contextmanager
    def fake_open_source(name, **_):
        yield FakeSource(items)

    writer = MagicMock()
    monkeypatch.setattr(runner, "open_source", fake_open_source)
    monkeypatch.setattr(runner, "load_bronze_catalog", MagicMock())
    monkeypatch.setattr(runner, "BronzeWriter", MagicMock(return_value=writer))
    return writer


def test_successful_run_appends_both_batches(monkeypatch):
    writer = patch_runner(monkeypatch, [EVENT, ERROR, EVENT])

    stats = runner.run_source(SourceName.HH)

    assert (stats.collected, stats.errors, stats.status) == (2, 1, RunStatus.PARTIAL)
    writer.ensure_tables.assert_called_once()
    append_call = writer.append_vacancies.call_args
    assert append_call.args[0] == [EVENT, EVENT]
    assert append_call.kwargs["run_id"] == stats.run_id
    assert writer.append_errors.call_args.args[0] == [ERROR]
    statuses = [call.args[0].status for call in writer.append_run_event.call_args_list]
    assert statuses == [RunStatus.RUNNING, RunStatus.PARTIAL]


def test_mid_run_crash_keeps_partial_data_and_records_fetch_error(monkeypatch):
    writer = patch_runner(monkeypatch, [EVENT, RuntimeError("source exploded")])

    stats = runner.run_source(SourceName.HH)

    assert stats.failed
    assert stats.status is RunStatus.FAILED
    assert stats.collected == 1
    # the crash itself lands in collect_errors, alongside item-level errors
    (errors,) = writer.append_errors.call_args.args
    assert len(errors) == 1
    assert errors[0].stage == "fetch"
    assert "source exploded" in errors[0].error


def test_config_error_propagates_without_touching_bronze(monkeypatch):
    writer = MagicMock()
    monkeypatch.setattr(
        runner,
        "open_source",
        MagicMock(side_effect=SourceConfigurationError("HH_API_KEY missing")),
    )
    monkeypatch.setattr(runner, "BronzeWriter", MagicMock(return_value=writer))

    with pytest.raises(SourceConfigurationError):
        runner.run_source(SourceName.HH)

    writer.ensure_tables.assert_not_called()
    writer.append_vacancies.assert_not_called()


def test_run_ids_are_unique():
    assert runner.new_run_id() != runner.new_run_id()


def test_all_item_errors_fail_the_run(monkeypatch):
    writer = patch_runner(monkeypatch, [ERROR])

    stats = runner.run_source(SourceName.HH)

    assert stats.status is RunStatus.FAILED
    assert stats.failed
    assert writer.append_vacancies.call_args.args[0] == []


def test_empty_run_is_not_publishable(monkeypatch):
    patch_runner(monkeypatch, [])

    stats = runner.run_source(SourceName.HH)

    assert stats.status is RunStatus.EMPTY
    assert stats.failed


def test_orchestrator_context_is_preserved(monkeypatch):
    writer = patch_runner(monkeypatch, [EVENT])
    start = datetime(2026, 7, 9, tzinfo=UTC)
    end = datetime(2026, 7, 10, tzinfo=UTC)

    stats = runner.run_source(
        SourceName.HH,
        run_id="scheduled__2026-07-09",
        data_interval_start=start,
        data_interval_end=end,
    )

    assert stats.run_id == "scheduled__2026-07-09"
    final_event = writer.append_run_event.call_args_list[-1].args[0]
    assert final_event.data_interval_start == start
    assert final_event.data_interval_end == end
