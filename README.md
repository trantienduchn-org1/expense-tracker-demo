# expense-tracker-demo

A small expense tracker used to showcase taskmill agent runs. FastAPI, stdlib `sqlite3`, and
one static HTML page with plain JS (no build step).

## Run

```sh
uv run expense-tracker            # http://127.0.0.1:8000
uv run expense-tracker --seed     # same, first inserting ~20 sample expenses if the DB is empty
```

The SQLite file defaults to `.data/expenses.db` (gitignored); set `EXPENSE_TRACKER_DB` to use
another path. Migrations in `src/expense_tracker/storage/migrations/` run at startup.

## API

- `GET /api/expenses`: list, newest date first; `amount` is a decimal string with 2 places ("12.50"), same as in POST (storage is integer cents)
- `POST /api/expenses`: `{"amount": "12.50", "category": "Food", "spent_on": "2026-11-20", "note": ""}`; 422 on bad input
- `DELETE /api/expenses/{id}`: 204, or 404 if missing
- `GET /api/categories`: Food, Transport, Housing, Fun, Other
- `GET /api/export.csv?start=...&end=...`: download expenses in `[start, end]` (`YYYY-MM-DD`) as CSV, oldest first; 422 on invalid range
- `GET /api/summary?month=YYYY-MM`: monthly total and per-category totals for the given month (`422` if missing or malformed)

## Test and check

These are exactly what CI runs:

```sh
uv run ruff format --check
uv run ruff check
uv run mypy
uv run pytest
```

See `AGENTS.md` for the rules agents follow.
