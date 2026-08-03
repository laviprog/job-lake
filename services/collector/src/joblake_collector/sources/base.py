from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from collections.abc import Iterator

    from joblake_collector.contracts import RawVacancyEvent, SourceName


class SourceConfigurationError(ValueError):
    """A source cannot be constructed from the current settings (e.g. missing API key)."""


@dataclass(frozen=True, slots=True)
class CollectError:
    """
    One failed unit of collection, destined for ``bronze.collect_errors``.
    """

    source: SourceName
    url: str | None
    stage: str  # list | detail | parse | fetch
    error: str


class Source(Protocol):
    """
    A vacancy source the collector can run.
    """

    name: SourceName

    def fetch(self) -> Iterator[RawVacancyEvent | CollectError]:
        """Run one collection pass, yielding envelopes and item-level errors."""
        ...
