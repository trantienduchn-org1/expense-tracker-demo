import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

MIGRATIONS_DIR = Path(__file__).parent / "migrations"


class Database:
    def __init__(self, path: Path, migrations_dir: Path = MIGRATIONS_DIR) -> None:
        self._path = path
        self._migrations_dir = migrations_dir

    @contextmanager
    def connect(self) -> Iterator[sqlite3.Connection]:
        """Open a short-lived connection; sqlite3 objects must not cross request threads."""
        connection = sqlite3.connect(self._path)
        connection.row_factory = sqlite3.Row
        try:
            with connection:
                yield connection
        finally:
            connection.close()

    def migrate(self) -> list[str]:
        """Apply unapplied numbered .sql files in name order; return the versions applied."""
        self._path.parent.mkdir(parents=True, exist_ok=True)
        applied_now: list[str] = []
        with self.connect() as connection:
            connection.execute(
                "CREATE TABLE IF NOT EXISTS schema_migrations ("
                "version TEXT PRIMARY KEY, applied_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)"
            )
            applied = {
                row[0] for row in connection.execute("SELECT version FROM schema_migrations")
            }
            for script in sorted(self._migrations_dir.glob("*.sql")):
                if script.stem in applied:
                    continue
                connection.executescript(script.read_text())
                connection.execute(
                    "INSERT INTO schema_migrations (version) VALUES (?)", (script.stem,)
                )
                applied_now.append(script.stem)
        return applied_now
