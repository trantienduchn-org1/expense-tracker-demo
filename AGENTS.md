# Rules for agents working in this repo

- Before every push, run all four checks CI runs and fix every failure:
  `uv run ruff format --check`, `uv run ruff check`, `uv run mypy`, `uv run pytest`.
- Keep the layering: `domain.py` (models, validation, repository port) imports nothing from
  `storage/` or `web/`; `storage/` implements the port; `web/` holds routes, Pydantic schemas
  and the static page. Wire things together only in `cli.py`.
- Schema changes go in a new numbered file in `src/expense_tracker/storage/migrations/`
  (next free number). Never edit a migration that is already merged.
- Add tests for every new behaviour, in `tests/`, against a temp SQLite file.
- Keep the UI plain HTML and JS in `web/static/`: no npm, no build step, no frontend framework.
- No comments that narrate code; a short docstring only where it explains why.
- Amounts are integer cents in domain and storage; decimals exist only at the API edge.
