from collections.abc import Iterator

import psycopg
import pytest
from fastapi.testclient import TestClient

from sales_agent.login import set_password
from sales_agent.web.server import app

PASSWORD = "una clave de señora"


@pytest.fixture
def client(test_database: str, saved_data: None, monkeypatch: pytest.MonkeyPatch) -> Iterator[TestClient]:
    """Give a browser on our own page, over HTTPS. Every example user has a password."""
    monkeypatch.setenv("DATABASE_URL", test_database)
    with psycopg.connect(test_database) as conn:
        for username in ("benjamin", "lucia", "diego", "diana", "sofia", "oscar", "admin"):
            set_password(conn, username, PASSWORD)
    with TestClient(app, base_url="https://testserver", headers={"Sec-Fetch-Site": "same-origin"}) as client:
        yield client
