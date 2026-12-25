import time
from collections.abc import Callable, Iterator

import psycopg
import pytest
from psycopg import Connection

from sales_agent.database import apply_migrations
from sales_agent.seed import seed_accounts, seed_products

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


@pytest.fixture
def saved_data(test_database: str) -> Iterator[None]:
    """Save the example data for real, because two connections cannot see each other's unsaved changes."""
    with psycopg.connect(test_database) as connection:
        seed_products(connection)
        seed_accounts(connection)
    yield
    with psycopg.connect(test_database) as connection:
        connection.execute(
            "TRUNCATE products, shops, users, drafts, draft_lines, orders, order_lines, claude_calls, sessions, conversations"
        )


@pytest.fixture
def wait_until_blocked(test_database: str) -> Callable[[Connection], None]:
    """Return a function that waits until another transaction is blocking the given connection."""

    def wait(blocked: Connection) -> None:
        pid = blocked.info.backend_pid
        deadline = time.monotonic() + 5
        with psycopg.connect(test_database, autocommit=True) as observer:
            while time.monotonic() < deadline:
                row = observer.execute("SELECT cardinality(pg_blocking_pids(%s))", (pid,)).fetchone()
                if row is not None and row[0] > 0:
                    return
                time.sleep(0.01)
        pytest.fail("the second connection never had to wait")

    return wait
