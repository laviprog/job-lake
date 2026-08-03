from enum import StrEnum

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field


class SourceName(StrEnum):
    HH = "hh"
    HABR_CAREER = "habr_career"


class RunStatus(StrEnum):
    """Lifecycle state of one logical collection run."""

    RUNNING = "running"
    SUCCESS = "success"
    PARTIAL = "partial"
    FAILED = "failed"
    EMPTY = "empty"


class RawVacancyEvent(BaseModel):
    """
    Envelope for one raw vacancy, appended to ``bronze.vacancies_raw``.
    """

    model_config = ConfigDict(frozen=True)

    source: SourceName
    source_id: str = Field(min_length=1)
    url: str = Field(min_length=1)
    fetched_at: AwareDatetime
    payload: str = Field(min_length=1)


class CollectionRunEvent(BaseModel):
    """Append-only state transition for one logical collection run."""

    model_config = ConfigDict(frozen=True)

    run_id: str = Field(min_length=1)
    source: SourceName
    status: RunStatus
    started_at: AwareDatetime
    recorded_at: AwareDatetime
    finished_at: AwareDatetime | None = None
    data_interval_start: AwareDatetime | None = None
    data_interval_end: AwareDatetime | None = None
    collected: int = Field(default=0, ge=0)
    errors: int = Field(default=0, ge=0)
    failure: str | None = None

    def model_post_init(self, __context: object) -> None:
        if (self.data_interval_start is None) != (self.data_interval_end is None):
            raise ValueError("data interval boundaries must be provided together")
        if (
            self.data_interval_start is not None
            and self.data_interval_end is not None
            and self.data_interval_start >= self.data_interval_end
        ):
            raise ValueError("data_interval_start must be before data_interval_end")
        if self.status is RunStatus.RUNNING and self.finished_at is not None:
            raise ValueError("a running event cannot have finished_at")
        if self.status is not RunStatus.RUNNING and self.finished_at is None:
            raise ValueError("a final run event must have finished_at")
