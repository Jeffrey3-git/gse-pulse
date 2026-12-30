"""Apply db/migrations/*.sql in order, once each.

Usage:  python -m gse_pulse.migrate
"""

from pathlib import Path

import psycopg

from gse_pulse.config import database_url

MIGRATIONS_DIR = Path(__file__).resolve().parents[2] / "db" / "migrations"


def migrate(url: str | None = None) -> list[str]:
    """Apply pending migrations; return the names applied."""
    applied = []
    with psycopg.connect(url or database_url()) as conn:
        conn.execute(
            "CREATE TABLE IF NOT EXISTS schema_migrations ("
            " name TEXT PRIMARY KEY, applied_at TIMESTAMPTZ NOT NULL DEFAULT now())"
        )
        done = {r[0] for r in conn.execute("SELECT name FROM schema_migrations")}
        for path in sorted(MIGRATIONS_DIR.glob("*.sql")):
            if path.name in done:
                continue
            with conn.transaction():
                conn.execute(path.read_text())
                conn.execute("INSERT INTO schema_migrations (name) VALUES (%s)", (path.name,))
            applied.append(path.name)
    return applied


if __name__ == "__main__":
    names = migrate()
    print("Applied: " + ", ".join(names) if names else "Up to date.")
