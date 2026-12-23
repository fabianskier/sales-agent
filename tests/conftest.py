from collections.abc import Iterator

import psycopg
import pytest
from psycopg import Connection

from sales_agent.database import apply_migrations

SERVER = "postgresql://sales_agent:local-only@127.0.0.1:5433"


@pytest.fixture(scope="session")
def test_database() -> str:
    """Create an empty test database once per run. The development database is never touched."""
    with psycopg.connect(f"{SERVER}/postgres", autocommit=True, connect_timeout=3) as conn:
        conn.execute("DROP DATABASE IF EXISTS sales_agent_test WITH (FORCE)")
        conn.execute("CREATE DATABASE sales_agent_test")

    url = f"{SERVER}/sales_agent_test"
    with psycopg.connect(url) as conn:
        apply_migrations(conn)
    return url


@pytest.fixture
def conn(test_database: str) -> Iterator[Connection]:
    """Give each test a connection and undo its changes at the end."""
    with psycopg.connect(test_database) as connection:
        yield connection
        connection.rollback()
