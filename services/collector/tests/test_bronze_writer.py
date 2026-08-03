from datetime import UTC, datetime

import pytest
from joblake_collector.bronze.writer import BronzeWriter
from joblake_collector.contracts import (
    CollectionRunEvent,
    RawVacancyEvent,
    RunStatus,
    SourceName,
)
from joblake_collector.sources.base import CollectError
from pyiceberg.catalog import load_catalog

FETCHED_AT = datetime(2026, 7, 10, 12, 0, tzinfo=UTC)


@pytest.fixture
def writer(tmp_path) -> BronzeWriter:
    """Writer over a local sqlite catalog — same pyiceberg code paths, no stack."""
    catalog = load_catalog(
        "test",
        type="sql",
        uri=f"sqlite:///{tmp_path}/catalog.db",
        warehouse=f"file://{tmp_path}",
    )
    writer = BronzeWriter(catalog)
    writer.ensure_tables()
    return writer


def make_event(source_id: str) -> RawVacancyEvent:
    return RawVacancyEvent(
        source=SourceName.HH,
        source_id=source_id,
        url=f"https://hh.ru/vacancy/{source_id}",
        fetched_at=FETCHED_AT,
        payload=f'{{"id": "{source_id}"}}',
    )


def test_append_vacancies_writes_envelopes_with_run_columns(writer):
    count = writer.append_vacancies([make_event("1"), make_event("2")], run_id="run-1")

    assert count == 2
    rows = writer._vacancies.scan().to_arrow().to_pylist()
    assert len(rows) == 2
    assert {row["source_id"] for row in rows} == {"1", "2"}
    assert all(row["run_id"] == "run-1" for row in rows)
    assert all(row["ingested_at"] is not None for row in rows)
    assert rows[0]["payload"] == '{"id": "1"}'


def test_append_errors_writes_error_rows(writer):
    error = CollectError(source=SourceName.HH, url=None, stage="fetch", error="boom")

    count = writer.append_errors([error], run_id="run-1")

    assert count == 1
    (row,) = writer._errors.scan().to_arrow().to_pylist()
    assert row["stage"] == "fetch"
    assert row["url"] is None
    assert row["error"] == "boom"


def test_append_run_events_preserves_lifecycle(writer):
    started = CollectionRunEvent(
        run_id="run-1",
        source=SourceName.HH,
        status=RunStatus.RUNNING,
        started_at=FETCHED_AT,
        recorded_at=FETCHED_AT,
    )
    finished_at = datetime(2026, 7, 10, 12, 1, tzinfo=UTC)
    completed = CollectionRunEvent(
        run_id="run-1",
        source=SourceName.HH,
        status=RunStatus.SUCCESS,
        started_at=FETCHED_AT,
        recorded_at=finished_at,
        finished_at=finished_at,
        collected=2,
    )

    writer.append_run_event(started)
    writer.append_run_event(completed)

    rows = writer._runs.scan().to_arrow().to_pylist()
    assert {row["status"] for row in rows} == {"running", "success"}
    success = next(row for row in rows if row["status"] == "success")
    assert success["collected"] == 2


def test_empty_batches_append_nothing(writer):
    assert writer.append_vacancies([], run_id="run-1") == 0
    assert writer.append_errors([], run_id="run-1") == 0
    assert len(writer._vacancies.scan().to_arrow()) == 0


def test_ensure_tables_is_idempotent(writer):
    writer.append_vacancies([make_event("1")], run_id="run-1")

    writer.ensure_tables()  # second run against existing tables must not fail

    assert len(writer._vacancies.scan().to_arrow()) == 1


def test_tables_are_partitioned_by_ingestion_day(writer):
    spec = writer._vacancies.spec()

    assert [field.name for field in spec.fields] == ["ingested_at_day"]
    assert [field.name for field in writer._runs.spec().fields] == ["recorded_at_day"]
