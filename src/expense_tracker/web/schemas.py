from datetime import date
from decimal import Decimal

from pydantic import BaseModel, Field

from expense_tracker.domain import MAX_NOTE_LENGTH, Category, Expense, NewExpense


class ExpenseIn(BaseModel):
    amount: Decimal = Field(gt=0, max_digits=10, decimal_places=2)
    category: Category
    spent_on: date
    note: str = Field(default="", max_length=MAX_NOTE_LENGTH)

    def to_domain(self) -> NewExpense:
        return NewExpense(
            amount_cents=int(self.amount * 100),
            category=self.category,
            spent_on=self.spent_on,
            note=self.note,
        )


class ExpenseOut(BaseModel):
    id: int
    amount: str
    category: Category
    spent_on: date
    note: str

    @classmethod
    def from_domain(cls, expense: Expense) -> "ExpenseOut":
        return cls(
            id=expense.id,
            amount=f"{expense.amount_cents // 100}.{expense.amount_cents % 100:02d}",
            category=expense.category,
            spent_on=expense.spent_on,
            note=expense.note,
        )
