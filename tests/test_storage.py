import sqlite3
from datetime import date
from pathlib import Path

import pytest

from expense_tracker.domain import Category, ExpenseSort, NewExpense
from expense_tracker.seed import Seeder
from expense_tracker.storage.database import Database
from expense_tracker.storage.sqlite_repository import SqliteExpenseRepository


def test_migrate_should_apply_scripts_once_when_run_twice(tmp_path: Path) -> None:
    # Setup
    database = Database(tmp_path / "m.db")

    # Execute
    first = database.migrate()
    second = database.migrate()

    # Assert
    assert first == ["0001_create_expenses"]
    assert second == []


def test_migrate_should_apply_new_script_in_order(tmp_path: Path) -> None:
    # Setup
    scripts = tmp_path / "scripts"
    scripts.mkdir()
    (scripts / "0001_a.sql").write_text("CREATE TABLE a (id INTEGER);")
    database = Database(tmp_path / "m.db", migrations_dir=scripts)
    database.migrate()
    (scripts / "0002_b.sql").write_text("CREATE TABLE b (id INTEGER);")

    # Execute
    applied = database.migrate()

    # Assert
    assert applied == ["0002_b"]
    with sqlite3.connect(tmp_path / "m.db") as connection:
        tables = {r[0] for r in connection.execute("SELECT name FROM sqlite_master")}
    assert {"a", "b", "schema_migrations"} <= tables


def test_seed_should_insert_sample_expenses_once(database: Database) -> None:
    # Setup
    repository = SqliteExpenseRepository(database)
    seeder = Seeder(repository)

    # Execute
    first = seeder.seed()
    second = seeder.seed()

    # Assert
    assert (first, second) == (20, 0)
    assert len(repository.list_newest_first()) == 20


def _seed_note_search_expenses(repository: SqliteExpenseRepository) -> None:
    samples = [
        ("2026-11-10", "Morning Coffee"),
        ("2026-11-15", "coffee beans"),
        ("2026-11-12", "100% juice"),
        ("2026-11-14", "bus_pass"),
        ("2026-11-11", "a\\b"),
        ("2026-11-20", "Rent"),
    ]
    for spent_on, note in samples:
        repository.add(
            NewExpense(
                amount_cents=500,
                category=Category.FOOD,
                spent_on=date.fromisoformat(spent_on),
                note=note,
            )
        )


def test_list_newest_first_should_match_case_insensitive_substring(database: Database) -> None:
    # Setup
    repository = SqliteExpenseRepository(database)
    _seed_note_search_expenses(repository)

    # Execute
    matches = repository.list_newest_first(note_query="COFFEE")

    # Assert
    assert [expense.note for expense in matches] == ["coffee beans", "Morning Coffee"]


@pytest.mark.parametrize(
    ("query", "expected_notes"),
    [
        ("%", ["100% juice"]),
        ("_", ["bus_pass"]),
        ("\\", ["a\\b"]),
    ],
)
def test_list_newest_first_should_treat_sql_wildcards_as_literals(
    database: Database, query: str, expected_notes: list[str]
) -> None:
    # Setup
    repository = SqliteExpenseRepository(database)
    _seed_note_search_expenses(repository)

    # Execute
    matches = repository.list_newest_first(note_query=query)

    # Assert
    assert [expense.note for expense in matches] == expected_notes


@pytest.mark.parametrize("query", [None, "", "   "])
def test_list_newest_first_should_return_all_when_query_blank(
    database: Database, query: str | None
) -> None:
    # Setup
    repository = SqliteExpenseRepository(database)
    _seed_note_search_expenses(repository)

    # Execute
    matches = repository.list_newest_first(note_query=query)

    # Assert
    assert [expense.note for expense in matches] == [
        "Rent",
        "coffee beans",
        "bus_pass",
        "100% juice",
        "a\\b",
        "Morning Coffee",
    ]


def _seed_sort_expenses(repository: SqliteExpenseRepository) -> None:
    samples = [
        ("2026-11-10", 2500, "Coffee beans"),
        ("2026-11-20", 500, "Morning coffee"),
        ("2026-11-15", 2500, "Dinner"),
        ("2026-11-15", 1200, "Coffee mug"),
    ]
    for spent_on, amount_cents, note in samples:
        repository.add(
            NewExpense(
                amount_cents=amount_cents,
                category=Category.FOOD,
                spent_on=date.fromisoformat(spent_on),
                note=note,
            )
        )


def test_list_newest_first_should_default_to_date_desc(database: Database) -> None:
    # Setup
    repository = SqliteExpenseRepository(database)
    _seed_sort_expenses(repository)

    # Execute
    expenses = repository.list_newest_first()

    # Assert
    assert [expense.note for expense in expenses] == [
        "Morning coffee",
        "Coffee mug",
        "Dinner",
        "Coffee beans",
    ]


@pytest.mark.parametrize(
    ("sort", "expected_notes"),
    [
        (ExpenseSort.DATE_DESC, ["Morning coffee", "Coffee mug", "Dinner", "Coffee beans"]),
        (ExpenseSort.DATE_ASC, ["Coffee beans", "Dinner", "Coffee mug", "Morning coffee"]),
        (ExpenseSort.AMOUNT_DESC, ["Dinner", "Coffee beans", "Coffee mug", "Morning coffee"]),
        (ExpenseSort.AMOUNT_ASC, ["Morning coffee", "Coffee mug", "Dinner", "Coffee beans"]),
    ],
)
def test_list_newest_first_should_order_by_sort_option(
    database: Database, sort: ExpenseSort, expected_notes: list[str]
) -> None:
    # Setup
    repository = SqliteExpenseRepository(database)
    _seed_sort_expenses(repository)

    # Execute
    expenses = repository.list_newest_first(sort=sort)

    # Assert
    assert [expense.note for expense in expenses] == expected_notes


@pytest.mark.parametrize(
    ("sort", "expected_notes"),
    [
        (ExpenseSort.AMOUNT_ASC, ["Morning coffee", "Coffee mug", "Coffee beans"]),
        (ExpenseSort.AMOUNT_DESC, ["Coffee beans", "Coffee mug", "Morning coffee"]),
    ],
)
def test_list_newest_first_should_compose_note_query_and_sort(
    database: Database, sort: ExpenseSort, expected_notes: list[str]
) -> None:
    # Setup
    repository = SqliteExpenseRepository(database)
    _seed_sort_expenses(repository)

    # Execute
    expenses = repository.list_newest_first(note_query="coffee", sort=sort)

    # Assert
    assert [expense.note for expense in expenses] == expected_notes


@pytest.mark.parametrize("sort", [ExpenseSort.AMOUNT_DESC, ExpenseSort.AMOUNT_ASC])
def test_list_newest_first_should_break_amount_and_date_ties_by_id_desc(
    database: Database, sort: ExpenseSort
) -> None:
    # Setup
    repository = SqliteExpenseRepository(database)
    for note in ("First", "Second"):
        repository.add(
            NewExpense(
                amount_cents=1500,
                category=Category.FOOD,
                spent_on=date(2026, 11, 15),
                note=note,
            )
        )

    # Execute
    expenses = repository.list_newest_first(sort=sort)

    # Assert
    assert [expense.note for expense in expenses] == ["Second", "First"]


@pytest.mark.parametrize("sort", [ExpenseSort.AMOUNT_DESC, ExpenseSort.AMOUNT_ASC])
def test_list_newest_first_should_break_amount_ties_by_spent_on_desc(
    database: Database, sort: ExpenseSort
) -> None:
    # Setup
    repository = SqliteExpenseRepository(database)
    for spent_on, note in (("2026-11-20", "Newer"), ("2026-11-10", "Older")):
        repository.add(
            NewExpense(
                amount_cents=1500,
                category=Category.FOOD,
                spent_on=date.fromisoformat(spent_on),
                note=note,
            )
        )

    # Execute
    expenses = repository.list_newest_first(sort=sort)

    # Assert
    assert [expense.note for expense in expenses] == ["Newer", "Older"]
