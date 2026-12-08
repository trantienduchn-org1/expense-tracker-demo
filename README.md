# expense-tracker-demo

A small expense tracker used to showcase taskmill agent runs. FastAPI, stdlib `sqlite3`, and
one static HTML page with plain JS (no build step).

## Requirements

Python 3.12+ and [`uv`](https://docs.astral.sh/uv/) are required to run and test the project locally.

## Run

```sh
uv run expense-tracker            # http://127.0.0.1:8000
uv run expense-tracker --seed     # same, first inserting ~20 sample expenses if the DB is empty
```

The SQLite file defaults to `.data/expenses.db` (gitignored); set `EXPENSE_TRACKER_DB` to use
another path. Migrations in `src/expense_tracker/storage/migrations/` run at startup.

## API

- `GET /api/expenses` (optional `?q=...&sort=...`): list expenses optionally filtered by case-insensitive literal substring match on `note` and sorted by `sort` (`date_desc`, `date_asc`, `amount_desc`, `amount_asc`; default `date_desc`; 422 on invalid values); `amount` is a decimal string with 2 places ("12.50"), same as in POST (storage is integer cents)
- `GET /api/export.csv?start=YYYY-MM-DD&end=YYYY-MM-DD`: download inclusive date-range expenses as CSV (oldest first, decimal amounts, formula-safe notes); 422 on bad dates or `start > end`
- `POST /api/expenses`: `{"amount": "12.50", "category": "Food", "spent_on": "2026-11-20", "note": ""}`; 422 on bad input
- `DELETE /api/expenses/{id}`: 204, or 404 if missing
- `GET /api/categories`: Food, Transport, Housing, Fun, Other
- `GET /api/summary?month=YYYY-MM`: monthly spending total and per-category breakdown in enum order; 422 on missing or invalid month

## Test and check

These are exactly what CI runs:

```sh
uv run ruff format --check
uv run ruff check
uv run mypy
uv run pytest
```

See `AGENTS.md` for the rules agents follow.
