from datetime import datetime
from typing import Any, Literal, Self

import httpx
from tenacity import (
    Retrying,
    retry_if_exception,
    stop_after_attempt,
    wait_exponential,
)

from joblake_collector.sources.hh.schema import HHVacanciesPage

# Statuses worth retrying: throttling and transient server errors.
_RETRYABLE_STATUSES = frozenset({429, 500, 502, 503, 504})


def _is_retryable(exc: BaseException) -> bool:
    """Return True for transport failures and retryable HTTP statuses."""
    if isinstance(exc, httpx.HTTPStatusError):
        return exc.response.status_code in _RETRYABLE_STATUSES
    return isinstance(exc, httpx.TransportError)


class HHClient:
    """Thin client for the HH API: raw bodies out, no payload validation."""

    def __init__(
        self,
        base_url: str,
        user_agent: str,
        api_key: str,  # api-key required
        timeout: float = 15.0,
        max_retries: int = 3,
        backoff_seconds: float = 1.0,
    ):
        self._client = httpx.Client(
            base_url=base_url,
            timeout=timeout,
            headers={
                "HH-User-Agent": user_agent,
                "Authorization": f"Bearer {api_key}",
            },
        )
        self._max_retries = max_retries
        self._backoff_seconds = backoff_seconds

    def get_vacancy(self, vacancy_id: str) -> str:
        """Return the vacancy-detail response body as is — it becomes the bronze payload."""
        return self._get(f"/vacancies/{vacancy_id}").text

    def get_vacancies(
        self,
        page: int | None = None,
        per_page: int | None = None,
        period: int | None = None,
        order_by: Literal["publication_time", "salary_desc", "salary_asc", "relevance", "distance"]
        | None = None,
        professional_role: int | None = None,
        date_from: datetime | None = None,
        date_to: datetime | None = None,
    ) -> HHVacanciesPage:
        """Get a page of vacancies from the HH API, returning a parsed pagination wrapper."""
        params = {
            "page": page,
            "per_page": per_page,
            "period": period,
            "order_by": order_by,
            "professional_role": professional_role,
            "date_from": date_from.isoformat() if date_from is not None else None,
            "date_to": date_to.isoformat() if date_to is not None else None,
        }

        params = {k: v for k, v in params.items() if v is not None}

        return HHVacanciesPage.model_validate_json(self._get("/vacancies", params=params).text)

    def _get(self, path: str, params: dict[str, Any] | None = None) -> httpx.Response:
        """GET with exponential-backoff retries on throttling and transient failures."""
        for attempt in Retrying(
            stop=stop_after_attempt(self._max_retries),
            wait=wait_exponential(multiplier=self._backoff_seconds),
            retry=retry_if_exception(_is_retryable),
            reraise=True,
        ):
            with attempt:
                response = self._client.get(path, params=params)
                response.raise_for_status()
                return response

        raise AssertionError("unreachable: Retrying reraises on failure")

    def close(self) -> None:
        """Close the underlying HTTP connection pool."""
        self._client.close()

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *_: object) -> None:
        self.close()
