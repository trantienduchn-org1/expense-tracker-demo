import re

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel

from expense_tracker.domain import Category, ExpenseRepository
from expense_tracker.web.money import format_cents

MONTH_PATTERN = re.compile(r"^(\d{4})-(0[1-9]|1[0-2])$")


class CategorySummaryOut(BaseModel):
    category: Category
    total: str


class MonthlySummaryOut(BaseModel):
    month: str
    total: str
    categories: list[CategorySummaryOut]


def _parse_month(month: str) -> tuple[int, int]:
    match = MONTH_PATTERN.fullmatch(month)
    if match is None:
        raise HTTPException(status_code=422, detail="month must be in YYYY-MM format")
    year, month_num = int(match.group(1)), int(match.group(2))
    if year < 1:
        raise HTTPException(status_code=422, detail="month must be in YYYY-MM format")
    return year, month_num


def create_summary_router(repository: ExpenseRepository) -> APIRouter:
    router = APIRouter()

    @router.get("/api/summary")
    def get_monthly_summary(month: str = Query(...)) -> MonthlySummaryOut:
        year, month_num = _parse_month(month)
        totals = repository.totals_by_category_for_month(year, month_num)
        categories = [
            CategorySummaryOut(
                category=category,
                total=format_cents(totals.get(category, 0)),
            )
            for category in Category
        ]
        return MonthlySummaryOut(
            month=month,
            total=format_cents(sum(totals.values())),
            categories=categories,
        )

    return router
