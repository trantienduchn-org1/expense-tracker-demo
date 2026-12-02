from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from expense_tracker.storage.database import Database
from expense_tracker.storage.sqlite_repository import SqliteExpenseRepository
from expense_tracker.web.app import create_app


@pytest.fixture
def database(tmp_path: Path) -> Database:
    db = Database(tmp_path / "test.db")
    db.migrate()
    return db


@pytest.fixture
def client(database: Database) -> Iterator[TestClient]:
    with TestClient(create_app(SqliteExpenseRepository(database))) as test_client:
        yield test_client
