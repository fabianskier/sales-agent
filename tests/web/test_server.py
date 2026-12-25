from collections.abc import Iterator

import psycopg
import pytest
from fastapi.testclient import TestClient

from sales_agent.login import set_password
from sales_agent.web.server import app

PASSWORD = "una clave de señora"
SAME_SITE = {"Sec-Fetch-Site": "same-origin"}


@pytest.fixture
def client(test_database: str, saved_data: None, monkeypatch: pytest.MonkeyPatch) -> Iterator[TestClient]:
    """Give a browser on our own page, over HTTPS. Lucía and the admin have a password."""
    monkeypatch.setenv("DATABASE_URL", test_database)
    with psycopg.connect(test_database) as conn:
        set_password(conn, "lucia", PASSWORD)
        set_password(conn, "admin", PASSWORD)
    with TestClient(app, base_url="https://testserver", headers=SAME_SITE) as client:
        yield client


def log_in(client: TestClient, username: str = "lucia", password: str = PASSWORD) -> int:
    return client.post("/api/login", json={"username": username, "password": password}).status_code


def test_logging_in_says_who_you_are(client: TestClient) -> None:
    assert client.get("/api/me").status_code == 401

    assert log_in(client) == 200

    assert client.get("/api/me").json() == {
        "username": "lucia",
        "name": "Lucía",
        "role": "buyer",
        "shop": "Despensa Ña Mari",
    }


def test_the_admin_has_no_shop(client: TestClient) -> None:
    assert log_in(client, "admin") == 200

    assert client.get("/api/me").json()["shop"] is None


def test_a_bad_password_and_an_unknown_user_look_the_same(client: TestClient) -> None:
    answers = [
        client.post("/api/login", json={"username": username, "password": "mala"}) for username in ("lucia", "nobody")
    ]

    assert [answer.status_code for answer in answers] == [401, 401]
    assert answers[0].content == answers[1].content
    assert "set-cookie" not in answers[0].headers


def test_failed_logins_are_saved_and_block(client: TestClient) -> None:
    for _ in range(5):
        assert log_in(client, password="mala") == 401

    assert log_in(client) == 401


def test_logging_out_also_kills_a_copied_cookie(client: TestClient) -> None:
    log_in(client)
    copied = client.cookies["session"]

    assert client.post("/api/logout").status_code == 204
    assert client.get("/api/me").status_code == 401

    client.cookies.set("session", copied)
    assert client.get("/api/me").status_code == 401


def test_the_cookie_is_protected(client: TestClient) -> None:
    answer = client.post("/api/login", json={"username": "lucia", "password": PASSWORD})

    cookie = answer.headers["set-cookie"].lower()
    assert "httponly" in cookie
    assert "secure" in cookie
    assert "samesite=lax" in cookie


@pytest.mark.parametrize(
    ("headers", "status"),
    [
        ({"Sec-Fetch-Site": "same-origin"}, 204),
        ({"Sec-Fetch-Site": "cross-site"}, 403),
        ({"Sec-Fetch-Site": "same-site"}, 403),
        ({"Sec-Fetch-Site": "cross-site", "Origin": "https://testserver"}, 403),
        ({"Origin": "https://testserver"}, 204),
        ({"Origin": "https://evil.example"}, 403),
        ({"Origin": "null"}, 403),
        ({}, 403),
    ],
)
def test_other_websites_cannot_change_anything(client: TestClient, headers: dict[str, str], status: int) -> None:
    del client.headers["Sec-Fetch-Site"]

    assert client.post("/api/logout", headers=headers).status_code == status
