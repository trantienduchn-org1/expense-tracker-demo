import csv
import io
from datetime import date

from fastapi import APIRouter, HTTPException, Response

from expense_tracker.domain import Expense, ExpenseRepository
from expense_tracker.web.money import format_cents

FORMULA_PREFIXES = ("=", "+", "-", "@", "\t", "\r")


def _neutralize_formula(value: str) -> str:
    """Prefix spreadsheet-formula characters so CSV cells cannot execute on open."""
    if value and value[0] in FORMULA_PREFIXES:
        return f"'{value}"
    return value


def format_expenses_csv(expenses: list[Expense]) -> str:
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(["date", "category", "amount", "note"])
    for expense in expenses:
        writer.writerow(
            [
                expense.spent_on.isoformat(),
                expense.category.value,
                format_cents(expense.amount_cents),
                _neutralize_formula(expense.note),
            ]
        )
    return buffer.getvalue()


def create_export_router(repository: ExpenseRepository) -> APIRouter:
    router = APIRouter()

    @router.get("/api/export.csv")
    def export_csv(start: date, end: date) -> Response:
        if start > end:
            raise HTTPException(status_code=422, detail="start must be on or before end")
        expenses = repository.list_between(start, end)
        filename = f"expenses-{start.isoformat()}-{end.isoformat()}.csv"
        return Response(
            content=format_expenses_csv(expenses),
            media_type="text/csv",
            headers={"Content-Disposition": f'attachment; filename="{filename}"'},
        )

    return router
