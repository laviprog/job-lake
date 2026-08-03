from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import UTC, datetime

import structlog

from joblake_collector.bronze.catalog import load_bronze_catalog
from joblake_collector.bronze.writer import BronzeWriter
from joblake_collector.contracts import (
    CollectionRunEvent,
    RawVacancyEvent,
    RunStatus,
    SourceName,
)
from joblake_collector.log_config import get_log
from joblake_collector.sources import CollectError, SourceConfigurationError, open_source

log = get_log(__name__)


class RunParameterError(ValueError):
    """The orchestrator supplied an invalid logical run context."""


@dataclass(frozen=True, slots=True)
class RunStats:
    """Outcome of one collection run, used for logging and the exit code."""

    run_id: str
    source: SourceName
    collected: int
    errors: int
    status: RunStatus

    @property
    def failed(self) -> bool:
        """Whether an orchestrator must block downstream processing."""
        return self.status is not RunStatus.SUCCESS


def new_run_id() -> str:
    """Trace id shared by every bronze row written during one run."""
    return f"{datetime.now(UTC):%Y%m%dT%H%M%S}-{uuid.uuid4().hex[:8]}"


def run_source(
    name: SourceName,
    *,
    run_id: str | None = None,
    data_interval_start: datetime | None = None,
    data_interval_end: datetime | None = None,
) -> RunStats:
    """Collect one source and append the batch to bronze."""
    _validate_run_parameters(run_id, data_interval_start, data_interval_end)
    run_id = run_id or new_run_id()
    with structlog.contextvars.bound_contextvars(run_id=run_id, source=name.value):
        return _run_source(
            name,
            run_id=run_id,
            data_interval_start=data_interval_start,
            data_interval_end=data_interval_end,
        )


def _run_source(
    name: SourceName,
    *,
    run_id: str,
    data_interval_start: datetime | None,
    data_interval_end: datetime | None,
) -> RunStats:
    started_at = datetime.now(UTC)
    log.info("run.start")

    events: list[RawVacancyEvent] = []
    errors: list[CollectError] = []
    source_failed = False
    failure: str | None = None
    writer: BronzeWriter

    try:
        with open_source(
            name,
            data_interval_start=data_interval_start,
            data_interval_end=data_interval_end,
        ) as source:
            writer = BronzeWriter(load_bronze_catalog())
            writer.ensure_tables()
            writer.append_run_event(
                CollectionRunEvent(
                    run_id=run_id,
                    source=name,
                    status=RunStatus.RUNNING,
                    started_at=started_at,
                    recorded_at=started_at,
                    data_interval_start=data_interval_start,
                    data_interval_end=data_interval_end,
                )
            )

            try:
                for item in source.fetch():
                    if isinstance(item, RawVacancyEvent):
                        events.append(item)
                    else:
                        errors.append(item)
            except Exception as exc:
                source_failed = True
                failure = f"{type(exc).__name__}: {exc}"
                log.error("run.fetch.failed", error=str(exc), exc_info=True)
                errors.append(
                    CollectError(
                        source=name,
                        url=None,
                        stage="fetch",
                        error=failure,
                    )
                )
    except SourceConfigurationError:
        # nothing was collected and bronze must not be touched — let the CLI report it
        raise

    writer.append_vacancies(events, run_id=run_id)
    writer.append_errors(errors, run_id=run_id)

    status = _resolve_status(len(events), len(errors), source_failed=source_failed)
    finished_at = datetime.now(UTC)
    writer.append_run_event(
        CollectionRunEvent(
            run_id=run_id,
            source=name,
            status=status,
            started_at=started_at,
            recorded_at=finished_at,
            finished_at=finished_at,
            data_interval_start=data_interval_start,
            data_interval_end=data_interval_end,
            collected=len(events),
            errors=len(errors),
            failure=failure,
        )
    )

    stats = RunStats(
        run_id=run_id,
        source=name,
        collected=len(events),
        errors=len(errors),
        status=status,
    )
    log.info(
        "run.done",
        collected=stats.collected,
        errors=stats.errors,
        status=stats.status.value,
    )
    return stats


def _resolve_status(collected: int, errors: int, *, source_failed: bool) -> RunStatus:
    if source_failed or (errors > 0 and collected == 0):
        return RunStatus.FAILED
    if errors > 0:
        return RunStatus.PARTIAL
    if collected == 0:
        return RunStatus.EMPTY
    return RunStatus.SUCCESS


def _validate_run_parameters(
    run_id: str | None,
    data_interval_start: datetime | None,
    data_interval_end: datetime | None,
) -> None:
    if run_id is not None and not run_id.strip():
        raise RunParameterError("run_id cannot be empty")
    if (data_interval_start is None) != (data_interval_end is None):
        raise RunParameterError("data interval boundaries must be provided together")
    if data_interval_start is None or data_interval_end is None:
        return
    if data_interval_start.tzinfo is None or data_interval_end.tzinfo is None:
        raise RunParameterError("data interval boundaries must be timezone-aware")
    if data_interval_start >= data_interval_end:
        raise RunParameterError("data_interval_start must be before data_interval_end")
