from typing import Any

from pydantic import BaseModel, ConfigDict


class HHVacanciesPage(BaseModel):
    """
    Pagination wrapper of ``GET /vacancies``.
    """

    model_config = ConfigDict(extra="ignore")

    items: list[dict[str, Any]]
    found: int
    pages: int
    page: int
    per_page: int
