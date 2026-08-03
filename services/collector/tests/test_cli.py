import logging
from unittest.mock import MagicMock

import pytest
import structlog
from joblake_collector import cli, runner
from joblake_collector.config import settings
from joblake_collector.contracts import RunStatus, SourceName
from joblake_collector.runner import RunStats
from joblake_collector.sources import SourceConfigurationError
from typer.testing import CliRunner

cli_runner = CliRunner()


@pytest.fixture(autouse=True)
def reset_logging_after_test():
    yield
    structlog.contextvars.clear_contextvars()
    structlog.reset_defaults()
    logging.getLogger().handlers.clear()


def make_stats(failed: bool = False) -> RunStats:
    status = RunStatus.FAILED if failed else RunStatus.SUCCESS
    return RunStats(run_id="run-1", source=SourceName.HH, collected=1, errors=0, status=status)


def test_run_requires_source_option():
    result = cli_runner.invoke(cli.app, ["run"])

    assert result.exit_code != 0


def test_run_rejects_unknown_source():
    result = cli_runner.invoke(cli.app, ["run", "--source", "linkedin"])

    assert result.exit_code != 0


def test_hh_without_api_key_exits_with_config_error(monkeypatch):
    monkeypatch.setattr(settings, "HH_API_KEY", None)
    monkeypatch.setattr(
        runner, "run_source", MagicMock(side_effect=SourceConfigurationError("HH_API_KEY missing"))
    )

    result = cli_runner.invoke(cli.app, ["run", "--source", "hh"])

    assert result.exit_code == 2


def test_successful_run_exits_zero(monkeypatch):
    monkeypatch.setattr(runner, "run_source", MagicMock(return_value=make_stats()))

    result = cli_runner.invoke(cli.app, ["run", "--source", "habr_career"])

    assert result.exit_code == 0


def test_partial_failure_exits_one(monkeypatch):
    monkeypatch.setattr(runner, "run_source", MagicMock(return_value=make_stats(failed=True)))

    result = cli_runner.invoke(cli.app, ["run", "--source", "hh"])

    assert result.exit_code == 1


def test_run_forwards_orchestrator_context(monkeypatch):
    run_source = MagicMock(return_value=make_stats())
    monkeypatch.setattr(runner, "run_source", run_source)

    result = cli_runner.invoke(
        cli.app,
        [
            "run",
            "--source",
            "hh",
            "--run-id",
            "scheduled__2026-07-10",
            "--data-interval-start",
            "2026-07-10T00:00:00+00:00",
            "--data-interval-end",
            "2026-07-11T00:00:00+00:00",
        ],
    )

    assert result.exit_code == 0
    assert run_source.call_args.kwargs["run_id"] == "scheduled__2026-07-10"
    assert run_source.call_args.kwargs["data_interval_start"].tzinfo is not None


def test_run_rejects_incomplete_interval(monkeypatch):
    monkeypatch.setattr(
        runner,
        "run_source",
        MagicMock(side_effect=runner.RunParameterError("boundaries must be provided together")),
    )

    result = cli_runner.invoke(cli.app, ["run", "--source", "hh"])

    assert result.exit_code != 0
    assert "boundaries must be provided together" in result.output
