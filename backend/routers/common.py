"""Shared pagination and date-range helpers."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from fastapi import Query

from ..errors import APIError
from ..schemas import Page


@dataclass
class Pagination:
    limit: int
    offset: int

    def page(self, total: int) -> Page:
        return Page(limit=self.limit, offset=self.offset, total=total)


def pagination(
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
) -> Pagination:
    return Pagination(limit=limit, offset=offset)


def validate_range(start: datetime | None, end: datetime | None) -> None:
    if start is not None and end is not None and start > end:
        raise APIError(422, "VALIDATION_ERROR", "`from` debe ser anterior a `to`.")
