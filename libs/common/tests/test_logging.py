import json
import logging

import structlog
from joblake_common import BaseAppSettings, configure_logging, get_logger


def test_base_settings_is_dev():
    assert BaseAppSettings(ENV="dev").is_dev is True
    assert BaseAppSettings(ENV="PROD").is_dev is False


def test_configure_logging_prod_emits_json(capsys):
    configure_logging("collector", BaseAppSettings(ENV="prod", LOG_LEVEL="INFO"))
    try:
        get_logger().info("hello", run_id="abc123")
        out = capsys.readouterr().err or capsys.readouterr().out
        record = json.loads(out.strip().splitlines()[-1])
        assert record["event"] == "hello"
        assert record["run_id"] == "abc123"
        assert record["service"] == "collector"
    finally:
        structlog.contextvars.clear_contextvars()
        structlog.reset_defaults()
        logging.getLogger().handlers.clear()
