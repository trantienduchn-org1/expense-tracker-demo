import re
from datetime import date
from typing import Annotated

from fastapi import APIRouter, Query
from pydantic import AfterValidator, BaseModel

from expense_tracker.domain import Category, ExpenseRepository


def _format_cents(cents: int) -> str:
    return f"{cents // 100}.{cents % 100:02d}"


def _validate_month(value: str) -> str:
    if not re.fullmatch(r"[0-9]{4}-[0-9]{2}", value):
        raise ValueError("month must be in YYYY-MM format")
    year = int(value[:4])
    month_num = int(value[5:])
    try:
        date(year, month_num, 1)
    except ValueError as error:
        raise ValueError("month must be a valid calendar month") from error
    return value


MonthParam = Annotated[str, Query(), AfterValidator(_validate_month)]


class CategorySummaryOut(BaseModel):
    category: Category
    total: str


class MonthlySummaryOut(BaseModel):
    month: str
    total: str
    categories: list[CategorySummaryOut]


def build_router(repository: ExpenseRepository) -> APIRouter:
    router = APIRouter()

    @router.get("/api/summary")
    def get_monthly_summary(month: MonthParam) -> MonthlySummaryOut:
        year = int(month[:4])
        month_num = int(month[5:])
        totals_by_category: dict[Category, int] = {category: 0 for category in Category}
        total_cents = 0

        for expense in repository.list_newest_first():
            if expense.spent_on.year == year and expense.spent_on.month == month_num:
                totals_by_category[expense.category] += expense.amount_cents
                total_cents += expense.amount_cents

        return MonthlySummaryOut(
            month=month,
            total=_format_cents(total_cents),
            categories=[
                CategorySummaryOut(
                    category=category,
                    total=_format_cents(totals_by_category[category]),
                )
                for category in Category
            ],
        )

    return router
