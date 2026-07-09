from __future__ import annotations

import logging
import logging.config
from typing import TYPE_CHECKING, Any, ClassVar

import structlog

if TYPE_CHECKING:
    from joblake_common.settings import BaseAppSettings

Logger = structlog.stdlib.BoundLogger


class Logging[RendererType]:
    """
    Base structlog + stdlib logging configuration.

    Subclasses only pick a final renderer (JSON vs console); everything else — the
    shared processor chain, stdlib bridge and logger levels — is defined once here.
    """

    timestamper = structlog.processors.TimeStamper(fmt="iso")
    shared_processors: ClassVar[list[Any]] = [
        structlog.contextvars.merge_contextvars,
        structlog.stdlib.add_log_level,
        structlog.stdlib.add_logger_name,
        structlog.stdlib.PositionalArgumentsFormatter(),
        timestamper,
        structlog.processors.UnicodeDecoder(),
        structlog.processors.StackInfoRenderer(),
    ]

    @classmethod
    def get_processors(cls) -> list[Any]:
        """Processors applied to structlog-native log calls."""
        return [
            *cls.shared_processors,
            structlog.processors.format_exc_info,
            structlog.stdlib.ProcessorFormatter.wrap_for_formatter,
        ]

    @classmethod
    def get_renderer(cls) -> RendererType:
        raise NotImplementedError

    @classmethod
    def configure_stdlib(
        cls, level: str = "INFO", loggers: dict[str, dict[str, Any]] | None = None
    ) -> None:
        """Route the standard library logging through the structlog formatter."""

        config = {
            "version": 1,
            "disable_existing_loggers": True,
            "formatters": {
                "joblake": {
                    "()": structlog.stdlib.ProcessorFormatter,
                    "processors": [
                        structlog.stdlib.ProcessorFormatter.remove_processors_meta,
                        cls.get_renderer(),
                    ],
                    "foreign_pre_chain": [
                        *cls.shared_processors,
                        structlog.processors.format_exc_info,
                    ],
                },
            },
            "handlers": {
                "default": {
                    "level": level,
                    "class": "logging.StreamHandler",
                    "formatter": "joblake",
                },
            },
            "loggers": {
                "": {"handlers": ["default"], "level": level, "propagate": False},
                **(loggers or {}),
            },
        }
        logging.config.dictConfig(config)

    @classmethod
    def configure_structlog(cls) -> None:
        structlog.configure_once(
            processors=cls.get_processors(),
            logger_factory=structlog.stdlib.LoggerFactory(),
            wrapper_class=structlog.stdlib.BoundLogger,
            cache_logger_on_first_use=True,
        )

    @classmethod
    def configure(cls, level: str) -> None:
        cls.configure_stdlib(level)
        cls.configure_structlog()


class Production(Logging[structlog.processors.JSONRenderer]):
    """Production logging: single-line JSON."""

    @classmethod
    def get_renderer(cls) -> structlog.processors.JSONRenderer:
        return structlog.processors.JSONRenderer(ensure_ascii=False)


class Development(Logging[structlog.dev.ConsoleRenderer]):
    """Development logging: coloured, human-readable console output."""

    @classmethod
    def get_renderer(cls) -> structlog.dev.ConsoleRenderer:
        return structlog.dev.ConsoleRenderer()


def get_logger(name: str | None = None) -> Logger:
    """Return a structlog logger; call after ``configure_logging``."""
    return structlog.get_logger(name)


def configure_logging(service: str, settings: BaseAppSettings) -> None:
    """
    Configure logging for a service based on its settings.
    """
    config = Development if settings.is_dev else Production
    config.configure(settings.LOG_LEVEL)
    structlog.contextvars.bind_contextvars(service=service)
