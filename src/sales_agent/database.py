import os
from pathlib import Path

from psycopg import Connection

LOCAL_DATABASE_URL = "postgresql://sales_agent:local-only@127.0.0.1:5433/sales_agent"
MIGRATIONS = Path(__file__).parent / "migrations"


def database_url() -> str:
    """Return DATABASE_URL, or the local Docker database if it is not set."""
    return os.environ.get("DATABASE_URL", LOCAL_DATABASE_URL)


def apply_migrations(conn: Connection) -> list[str]:
    """Run the migrations that this database does not have yet and return their names."""
    conn.execute("CREATE TABLE IF NOT EXISTS schema_migrations (name text PRIMARY KEY)")
    done = {row[0] for row in conn.execute("SELECT name FROM schema_migrations")}

    applied = []
    for path in sorted(MIGRATIONS.glob("*.sql")):
        if path.name in done:
            continue
        conn.execute(path.read_bytes())
        conn.execute("INSERT INTO schema_migrations (name) VALUES (%s)", (path.name,))
        applied.append(path.name)
    return applied
