import sqlite3
from datetime import date
from pathlib import Path

from expense_tracker.domain import Category, NewExpense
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


def test_list_between_should_return_inclusive_range_oldest_first(database: Database) -> None:
    # Setup
    repository = SqliteExpenseRepository(database)
    repository.add(NewExpense(100, Category.FOOD, date(2026, 11, 1), "early"))
    first_mid = repository.add(NewExpense(200, Category.FOOD, date(2026, 11, 15), "mid-1"))
    second_mid = repository.add(NewExpense(300, Category.FOOD, date(2026, 11, 15), "mid-2"))
    repository.add(NewExpense(400, Category.FOOD, date(2026, 12, 1), "late"))

    # Execute
    expenses = repository.list_between(date(2026, 11, 1), date(2026, 11, 15))

    # Assert
    assert [e.note for e in expenses] == ["early", first_mid.note, second_mid.note]
    assert [e.id for e in expenses] == [1, first_mid.id, second_mid.id]
