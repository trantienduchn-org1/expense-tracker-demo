import argparse
import os
from pathlib import Path

import uvicorn

from expense_tracker.seed import Seeder
from expense_tracker.storage.database import Database
from expense_tracker.storage.sqlite_repository import SqliteExpenseRepository
from expense_tracker.web.app import create_app

DB_ENV_VAR = "EXPENSE_TRACKER_DB"
DEFAULT_DB_PATH = ".data/expenses.db"


def build_repository(db_path: Path) -> SqliteExpenseRepository:
    database = Database(db_path)
    database.migrate()
    return SqliteExpenseRepository(database)


def main() -> None:
    parser = argparse.ArgumentParser(prog="expense-tracker")
    parser.add_argument("--seed", action="store_true", help="insert sample expenses if empty")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()

    repository = build_repository(Path(os.environ.get(DB_ENV_VAR, DEFAULT_DB_PATH)))
    if args.seed:
        print(f"seeded {Seeder(repository).seed()} expenses")
    uvicorn.run(create_app(repository), host=args.host, port=args.port)
