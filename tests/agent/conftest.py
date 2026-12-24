from datetime import datetime

import pytest
from psycopg import Connection

from sales_agent.business import deliveries
from sales_agent.business.users import User, get_user
from sales_agent.seed import seed_accounts, seed_products


@pytest.fixture
def lucia(conn: Connection, monkeypatch: pytest.MonkeyPatch) -> User:
    """Load the example data and return a buyer from Luque, which has delivery on Tuesdays and Fridays."""
    monday = datetime(2026, 11, 9, 10, tzinfo=deliveries.PARAGUAY)
    monkeypatch.setattr(deliveries, "current_time", lambda: monday)
    seed_products(conn)
    seed_accounts(conn)
    user = get_user(conn, "lucia")
    assert user is not None
    return user
