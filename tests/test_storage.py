import sqlite3
from pathlib import Path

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
