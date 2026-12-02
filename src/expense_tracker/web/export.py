import csv
import io
import re
from datetime import date

from fastapi import APIRouter, HTTPException, Response

from expense_tracker.domain import Expense, ExpenseRepository

_DATE_PATTERN = re.compile(r"^[0-9]{4}-[0-9]{2}-[0-9]{2}$")
_FORMULA_PREFIXES = ("=", "+", "-", "@", "\t", "\r")
_CSV_HEADER = ["date", "category", "amount", "note"]


def _parse_iso_date(value: str, field_name: str) -> date:
    if not _DATE_PATTERN.fullmatch(value):
        raise HTTPException(
            status_code=422,
            detail=f"invalid {field_name} date {value!r}: expected YYYY-MM-DD",
        )
    try:
        return date.fromisoformat(value)
    except ValueError as error:
        raise HTTPException(
            status_code=422,
            detail=f"invalid {field_name} date {value!r}: {error}",
        ) from error


def _format_cents(cents: int) -> str:
    return f"{cents // 100}.{cents % 100:02d}"


def _sanitize_csv_cell(value: str) -> str:
    if value.startswith(_FORMULA_PREFIXES):
        return f"'{value}"
    return value


def _serialize_expenses_csv(expenses: list[Expense]) -> str:
    buffer = io.StringIO(newline="")
    writer = csv.writer(buffer)
    writer.writerow(_CSV_HEADER)
    for expense in expenses:
        writer.writerow(
            [
                expense.spent_on.isoformat(),
                expense.category.value,
                _format_cents(expense.amount_cents),
                _sanitize_csv_cell(expense.note),
            ]
        )
    return buffer.getvalue()


def build_router(repository: ExpenseRepository) -> APIRouter:
    router = APIRouter()

    @router.get("/api/export.csv")
    def export_csv(start: str, end: str) -> Response:
        start_date = _parse_iso_date(start, "start")
        end_date = _parse_iso_date(end, "end")
        if start_date > end_date:
            raise HTTPException(
                status_code=422,
                detail="start date must not be after end date",
            )

        filtered = [
            expense
            for expense in repository.list_newest_first()
            if start_date <= expense.spent_on <= end_date
        ]
        filtered.sort(key=lambda expense: (expense.spent_on, expense.id))

        filename = f"expenses-{start_date.isoformat()}-{end_date.isoformat()}.csv"
        return Response(
            content=_serialize_expenses_csv(filtered),
            media_type="text/csv; charset=utf-8",
            headers={"Content-Disposition": f'attachment; filename="{filename}"'},
        )

    return router
