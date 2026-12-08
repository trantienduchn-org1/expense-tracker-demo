from dataclasses import dataclass
from datetime import date
from enum import StrEnum
from typing import Protocol

MAX_NOTE_LENGTH = 200


class DomainError(Exception):
    pass


class Category(StrEnum):
    FOOD = "Food"
    TRANSPORT = "Transport"
    HOUSING = "Housing"
    FUN = "Fun"
    OTHER = "Other"


class ExpenseSort(StrEnum):
    DATE_DESC = "date_desc"
    DATE_ASC = "date_asc"
    AMOUNT_DESC = "amount_desc"
    AMOUNT_ASC = "amount_asc"


@dataclass(frozen=True)
class NewExpense:
    amount_cents: int
    category: Category
    spent_on: date
    note: str = ""

    def __post_init__(self) -> None:
        if self.amount_cents <= 0:
            raise DomainError(f"amount must be positive, got {self.amount_cents} cents")
        if len(self.note) > MAX_NOTE_LENGTH:
            raise DomainError(f"note is longer than {MAX_NOTE_LENGTH} characters")


@dataclass(frozen=True)
class Expense:
    id: int
    amount_cents: int
    category: Category
    spent_on: date
    note: str


class ExpenseRepository(Protocol):
    def add(self, expense: NewExpense) -> Expense: ...

    def list_newest_first(
        self,
        note_query: str | None = None,
        sort: ExpenseSort = ExpenseSort.DATE_DESC,
    ) -> list[Expense]: ...

    def delete(self, expense_id: int) -> bool:
        """Return False when no expense has this id."""
        ...
