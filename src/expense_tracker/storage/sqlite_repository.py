import sqlite3
from datetime import date

from expense_tracker.domain import Category, Expense, ExpenseRepository, ExpenseSort, NewExpense
from expense_tracker.storage.database import Database

_ORDER_BY_CLAUSES: dict[ExpenseSort, str] = {
    ExpenseSort.DATE_DESC: "ORDER BY spent_on DESC, id DESC",
    ExpenseSort.DATE_ASC: "ORDER BY spent_on ASC, id ASC",
    ExpenseSort.AMOUNT_DESC: "ORDER BY amount_cents DESC, spent_on DESC, id DESC",
    ExpenseSort.AMOUNT_ASC: "ORDER BY amount_cents ASC, spent_on DESC, id DESC",
}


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

    def list_newest_first(
        self,
        note_query: str | None = None,
        sort: ExpenseSort = ExpenseSort.DATE_DESC,
    ) -> list[Expense]:
        query = "SELECT id, amount_cents, category, spent_on, note FROM expenses "
        params: tuple[str, ...] = ()
        if note_query is not None and note_query.strip():
            query += "WHERE instr(lower(note), lower(?)) > 0 "
            params = (note_query,)
        query += _ORDER_BY_CLAUSES[sort]
        with self._database.connect() as connection:
            rows = connection.execute(query, params).fetchall()
        return [self._to_expense(row) for row in rows]

    def delete(self, expense_id: int) -> bool:
        with self._database.connect() as connection:
            cursor = connection.execute("DELETE FROM expenses WHERE id = ?", (expense_id,))
            return cursor.rowcount > 0

    @staticmethod
    def _to_expense(row: sqlite3.Row) -> Expense:
        return Expense(
            id=row["id"],
            amount_cents=row["amount_cents"],
            category=Category(row["category"]),
            spent_on=date.fromisoformat(row["spent_on"]),
            note=row["note"],
        )
