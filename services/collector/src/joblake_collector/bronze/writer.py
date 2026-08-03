from __future__ import annotations

from datetime import UTC, datetime
from typing import TYPE_CHECKING

import pyarrow as pa
from pyiceberg.io.pyarrow import schema_to_pyarrow

from joblake_collector.bronze.schemas import (
    COLLECT_ERRORS_PARTITION,
    COLLECT_ERRORS_SCHEMA,
    COLLECTION_RUNS_PARTITION,
    COLLECTION_RUNS_SCHEMA,
    VACANCIES_RAW_PARTITION,
    VACANCIES_RAW_SCHEMA,
)
from joblake_collector.config import settings
from joblake_collector.log_config import get_log

if TYPE_CHECKING:
    from collections.abc import Sequence

    from pyiceberg.catalog import Catalog
    from pyiceberg.table import Table

    from joblake_collector.contracts import CollectionRunEvent, RawVacancyEvent
    from joblake_collector.sources.base import CollectError

log = get_log(__name__)


class BronzeWriter:
    """
    Creates the bronze tables and appends collected batches to them.
    """

    def __init__(self, catalog: Catalog):
        self._catalog = catalog
        self._namespace = settings.BRONZE_NAMESPACE
        self._vacancies: Table | None = None
        self._errors: Table | None = None
        self._runs: Table | None = None

    def ensure_tables(self) -> None:
        """Create the namespace and both bronze tables if they do not exist yet."""
        self._catalog.create_namespace_if_not_exists(self._namespace)

        self._vacancies = self._catalog.create_table_if_not_exists(
            f"{self._namespace}.{settings.BRONZE_VACANCIES_TABLE}",
            schema=VACANCIES_RAW_SCHEMA,
            partition_spec=VACANCIES_RAW_PARTITION,
        )
        self._errors = self._catalog.create_table_if_not_exists(
            f"{self._namespace}.{settings.BRONZE_ERRORS_TABLE}",
            schema=COLLECT_ERRORS_SCHEMA,
            partition_spec=COLLECT_ERRORS_PARTITION,
        )
        self._runs = self._catalog.create_table_if_not_exists(
            f"{self._namespace}.{settings.BRONZE_RUNS_TABLE}",
            schema=COLLECTION_RUNS_SCHEMA,
            partition_spec=COLLECTION_RUNS_PARTITION,
        )

    def append_run_event(self, event: CollectionRunEvent) -> None:
        """Append one lifecycle transition to ``collection_runs``."""
        if self._runs is None:
            raise RuntimeError("call ensure_tables() before appending")

        row = {
            "run_id": event.run_id,
            "source": event.source.value,
            "status": event.status.value,
            "started_at": event.started_at,
            "recorded_at": event.recorded_at,
            "finished_at": event.finished_at,
            "data_interval_start": event.data_interval_start,
            "data_interval_end": event.data_interval_end,
            "collected": event.collected,
            "errors": event.errors,
            "failure": event.failure,
        }
        self._runs.append(
            pa.Table.from_pylist([row], schema=schema_to_pyarrow(COLLECTION_RUNS_SCHEMA))
        )
        log.info("bronze.run.appended", run_id=event.run_id, status=event.status.value)

    def append_vacancies(self, events: Sequence[RawVacancyEvent], *, run_id: str) -> int:
        """Append one run's envelopes to ``vacancies_raw`` in a single commit."""
        if self._vacancies is None:
            raise RuntimeError("call ensure_tables() before appending")
        if not events:
            return 0

        ingested_at = datetime.now(UTC)
        rows = [
            {
                "source": event.source.value,
                "source_id": event.source_id,
                "url": event.url,
                "fetched_at": event.fetched_at,
                "payload": event.payload,
                "run_id": run_id,
                "ingested_at": ingested_at,
            }
            for event in events
        ]

        self._vacancies.append(
            pa.Table.from_pylist(rows, schema=schema_to_pyarrow(VACANCIES_RAW_SCHEMA))
        )
        log.info("bronze.vacancies.appended", rows=len(rows), run_id=run_id)
        return len(rows)

    def append_errors(self, errors: Sequence[CollectError], *, run_id: str) -> int:
        """Append one run's collect errors to ``collect_errors`` in a single commit."""
        if self._errors is None:
            raise RuntimeError("call ensure_tables() before appending")
        if not errors:
            return 0

        ingested_at = datetime.now(UTC)
        rows = [
            {
                "source": error.source.value,
                "url": error.url,
                "stage": error.stage,
                "error": error.error,
                "run_id": run_id,
                "ingested_at": ingested_at,
            }
            for error in errors
        ]

        self._errors.append(
            pa.Table.from_pylist(rows, schema=schema_to_pyarrow(COLLECT_ERRORS_SCHEMA))
        )
        log.info("bronze.errors.appended", rows=len(rows), run_id=run_id)
        return len(rows)
