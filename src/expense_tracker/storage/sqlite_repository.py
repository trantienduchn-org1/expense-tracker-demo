import calendar
import sqlite3
from datetime import date

from expense_tracker.domain import Category, Expense, ExpenseRepository, NewExpense
from expense_tracker.storage.database import Database


class SqliteExpenseRepository(ExpenseRepository):
    def __init__(self, database: Database) -> None:
        self._database = database

    def add(self, expense: NewExpense) -> Expense:
        with self._database.connect() as connection:
            cursor = connection.execute(
                "INSERT INTO expenses (amount_cents, category, spent_on, note) VALUES (?, ?, ?, ?)",
                (
                    expense.amount_cents,
                    expense.category.value,
                    expense.spent_on.isoformat(),
                    expense.note,
                ),
            )
            assert cursor.lastrowid is not None
            return Expense(
                cursor.lastrowid,
                expense.amount_cents,
                expense.category,
                expense.spent_on,
                expense.note,
            )

    def list_newest_first(self) -> list[Expense]:
        with self._database.connect() as connection:
            rows = connection.execute(
                "SELECT id, amount_cents, category, spent_on, note FROM expenses "
                "ORDER BY spent_on DESC, id DESC"
            ).fetchall()
        return [self._to_expense(row) for row in rows]

    def list_between(self, start: date, end: date) -> list[Expense]:
        with self._database.connect() as connection:
            rows = connection.execute(
                "SELECT id, amount_cents, category, spent_on, note FROM expenses "
                "WHERE spent_on >= ? AND spent_on <= ? "
                "ORDER BY spent_on ASC, id ASC",
                (start.isoformat(), end.isoformat()),
            ).fetchall()
        return [self._to_expense(row) for row in rows]

    def delete(self, expense_id: int) -> bool:
        with self._database.connect() as connection:
            cursor = connection.execute("DELETE FROM expenses WHERE id = ?", (expense_id,))
            return cursor.rowcount > 0

    def totals_by_category_for_month(self, year: int, month: int) -> dict[Category, int]:
        _, last_day = calendar.monthrange(year, month)
        start = date(year, month, 1).isoformat()
        end = date(year, month, last_day).isoformat()
        with self._database.connect() as connection:
            rows = connection.execute(
                "SELECT category, COALESCE(SUM(amount_cents), 0) AS total "
                "FROM expenses WHERE spent_on BETWEEN ? AND ? GROUP BY category",
                (start, end),
            ).fetchall()
        return {Category(row["category"]): int(row["total"]) for row in rows}

    @staticmethod
    def _to_expense(row: sqlite3.Row) -> Expense:
        return Expense(
            id=row["id"],
            amount_cents=row["amount_cents"],
            category=Category(row["category"]),
            spent_on=date.fromisoformat(row["spent_on"]),
            note=row["note"],
        )
