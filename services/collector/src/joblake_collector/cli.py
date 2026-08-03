from typing import Annotated

import typer
from pydantic import AwareDatetime, TypeAdapter, ValidationError

from joblake_collector import runner
from joblake_collector.contracts import SourceName
from joblake_collector.log_config import configure as configure_logging
from joblake_collector.log_config import get_log
from joblake_collector.sources import SourceConfigurationError

app = typer.Typer(
    name="collector",
    help="JobLake collector: fetch raw vacancies and append them to the bronze layer.",
    no_args_is_help=True,
    add_completion=False,
)

log = get_log("joblake_collector")
aware_datetime = TypeAdapter(AwareDatetime)


@app.callback()
def main() -> None:
    """Configure logging once for every subcommand."""
    configure_logging("joblake_collector")


@app.command()
def run(
    source: Annotated[
        SourceName,
        typer.Option(
            "--source",
            "-s",
            help="Which source to collect from.",
            case_sensitive=False,
        ),
    ],
    run_id: Annotated[
        str | None,
        typer.Option("--run-id", help="Stable logical run id supplied by the orchestrator."),
    ] = None,
    data_interval_start: Annotated[
        str | None,
        typer.Option("--data-interval-start", help="Inclusive ISO-8601 interval boundary."),
    ] = None,
    data_interval_end: Annotated[
        str | None,
        typer.Option("--data-interval-end", help="Exclusive ISO-8601 interval boundary."),
    ] = None,
) -> None:
    """Run one logical collection interval and exit.

    Exit codes: 0 — complete non-empty run; 1 — partial, failed, or empty run;
    2 — invalid source configuration, nothing was collected.
    """
    try:
        parsed_start = _parse_boundary(data_interval_start, option="--data-interval-start")
        parsed_end = _parse_boundary(data_interval_end, option="--data-interval-end")
        stats = runner.run_source(
            source,
            run_id=run_id,
            data_interval_start=parsed_start,
            data_interval_end=parsed_end,
        )
    except SourceConfigurationError as exc:
        log.error("collector.config.invalid", error=str(exc))
        raise typer.Exit(2) from exc
    except runner.RunParameterError as exc:
        raise typer.BadParameter(str(exc)) from exc

    if stats.failed:
        raise typer.Exit(1)


def _parse_boundary(value: str | None, *, option: str) -> AwareDatetime | None:
    if value is None:
        return None
    try:
        return aware_datetime.validate_python(value)
    except ValidationError as exc:
        raise typer.BadParameter(
            "expected an ISO-8601 datetime with timezone", param_hint=option
        ) from exc
