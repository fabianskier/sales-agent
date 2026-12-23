from collections.abc import Iterator
from pathlib import Path

import psycopg
import pytest
from psycopg import Connection

SERVER = "postgresql://sales_agent:local-only@127.0.0.1:5433"
MIGRATIONS = Path(__file__).parent.parent / "src" / "sales_agent" / "migrations"


@pytest.fixture(scope="session")
def test_database() -> str:
    """Create an empty test database once per run. The development database is never touched."""
    with psycopg.connect(f"{SERVER}/postgres", autocommit=True, connect_timeout=3) as conn:
        conn.execute("DROP DATABASE IF EXISTS sales_agent_test WITH (FORCE)")
        conn.execute("CREATE DATABASE sales_agent_test")

    url = f"{SERVER}/sales_agent_test"
    with psycopg.connect(url) as conn:
        for migration in sorted(MIGRATIONS.glob("*.sql")):
            conn.execute(migration.read_bytes())
    return url


@pytest.fixture
def conn(test_database: str) -> Iterator[Connection]:
    """Give each test a connection and undo its changes at the end."""
    with psycopg.connect(test_database) as connection:
        yield connection
        connection.rollback()
