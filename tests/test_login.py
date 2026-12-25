import threading

import psycopg
import pytest
from psycopg import Connection

import sales_agent.login
from sales_agent.business.users import get_user
from sales_agent.login import MAX_FAILED_LOGINS, log_in, log_out, session_user, set_password
from sales_agent.seed import seed_accounts

PASSWORD = "una clave de señora"
WRONG = "otra clave cualquiera"


@pytest.fixture
def lucia(conn: Connection) -> Connection:
    """Give a database where only Lucía has a password."""
    seed_accounts(conn)
    set_password(conn, "lucia", PASSWORD)
    return conn


def fail(conn: Connection, times: int) -> None:
    for _ in range(times):
        assert log_in(conn, "lucia", WRONG) is None


def test_the_session_says_who_logged_in(lucia: Connection) -> None:
    token = log_in(lucia, "lucia", PASSWORD)

    assert token is not None
    assert session_user(lucia, token) == get_user(lucia, "lucia")


@pytest.mark.parametrize(
    ("username", "password"),
    [
        ("lucia", WRONG),
        ("lucia", ""),
        ("lucia", PASSWORD.upper()),
        ("lucia", "x" * 1_000_000),
        ("lucia", "\x00\ud800"),
        ("nobody", PASSWORD),
        ("\x00", PASSWORD),
        ("\ud800", PASSWORD),
        ("lucia' OR '1'='1", PASSWORD),
        ("sofia", ""),  # She has no password yet.
    ],
)
def test_rejects_a_bad_login(lucia: Connection, username: str, password: str) -> None:
    assert log_in(lucia, username, password) is None
    assert lucia.execute("SELECT count(*) FROM sessions").fetchone() == (0,)


def test_accepts_the_username_as_a_phone_writes_it(lucia: Connection) -> None:
    assert log_in(lucia, " Lucia ", PASSWORD) is not None


def test_accepts_an_accent_sent_as_two_characters(lucia: Connection) -> None:
    assert log_in(lucia, "lucia", PASSWORD.replace("ñ", "n\u0303")) is not None


def test_the_database_has_neither_the_password_nor_the_token(lucia: Connection) -> None:
    token = log_in(lucia, "lucia", PASSWORD)
    assert token is not None

    stored = str(lucia.execute("SELECT password_hash, token_hash FROM users JOIN sessions ON user_id = id").fetchall())

    assert "$argon2id$" in stored
    assert PASSWORD not in stored
    assert token not in stored


def test_equal_passwords_have_different_hashes(lucia: Connection) -> None:
    set_password(lucia, "sofia", PASSWORD)

    row = lucia.execute("SELECT count(DISTINCT password_hash) FROM users").fetchone()

    assert row == (2,)


@pytest.mark.parametrize("token", ["", "invented", "\x00", "\ud800"])
def test_an_invented_token_is_nobody(lucia: Connection, token: str) -> None:
    log_in(lucia, "lucia", PASSWORD)

    assert session_user(lucia, token) is None


def test_an_expired_session_is_nobody(lucia: Connection) -> None:
    token = log_in(lucia, "lucia", PASSWORD)
    assert token is not None

    lucia.execute("UPDATE sessions SET expires_at = expires_at - interval '12 hours'")

    assert session_user(lucia, token) is None


def test_logging_out_closes_only_that_session(lucia: Connection) -> None:
    phone = log_in(lucia, "lucia", PASSWORD)
    computer = log_in(lucia, "lucia", PASSWORD)
    assert phone is not None and computer is not None

    log_out(lucia, phone)

    assert session_user(lucia, phone) is None
    assert session_user(lucia, computer) is not None


def test_a_new_password_closes_the_sessions(lucia: Connection) -> None:
    token = log_in(lucia, "lucia", PASSWORD)
    assert token is not None

    set_password(lucia, "lucia", "una clave distinta")

    assert session_user(lucia, token) is None
    assert log_in(lucia, "lucia", PASSWORD) is None


@pytest.mark.parametrize("password", ["x" * 14, "x" * 129])
def test_rejects_a_password_that_is_too_short_or_too_long(lucia: Connection, password: str) -> None:
    with pytest.raises(ValueError, match="characters"):
        set_password(lucia, "lucia", password)


def test_cannot_set_the_password_of_an_unknown_user(lucia: Connection) -> None:
    with pytest.raises(ValueError, match="unknown user"):
        set_password(lucia, "nobody", PASSWORD)


def test_too_many_failures_block_even_the_right_password(lucia: Connection) -> None:
    fail(lucia, MAX_FAILED_LOGINS)

    assert log_in(lucia, "lucia", PASSWORD) is None


def test_the_block_ends_and_the_count_starts_again(lucia: Connection) -> None:
    fail(lucia, MAX_FAILED_LOGINS)
    lucia.execute("UPDATE users SET last_failed_login = last_failed_login - interval '15 minutes'")

    fail(lucia, 1)

    assert log_in(lucia, "lucia", PASSWORD) is not None


def test_a_good_login_clears_the_failures(lucia: Connection) -> None:
    fail(lucia, MAX_FAILED_LOGINS - 1)
    assert log_in(lucia, "lucia", PASSWORD) is not None

    fail(lucia, MAX_FAILED_LOGINS - 1)

    assert log_in(lucia, "lucia", PASSWORD) is not None


def test_a_block_does_not_close_an_open_session(lucia: Connection) -> None:
    token = log_in(lucia, "lucia", PASSWORD)
    assert token is not None

    fail(lucia, MAX_FAILED_LOGINS)

    assert session_user(lucia, token) is not None


@pytest.mark.parametrize("username", ["lucia", "sofia", "nobody", "\x00"])
def test_every_login_does_the_same_slow_work(lucia: Connection, monkeypatch: pytest.MonkeyPatch, username: str) -> None:
    """Otherwise a quick answer would reveal that the user does not exist or is blocked."""
    fail(lucia, MAX_FAILED_LOGINS)
    checks: list[str] = []

    def count(password_hash: str, password: str) -> bool:
        checks.append(password)
        return False

    monkeypatch.setattr(sales_agent.login, "_matches", count)

    log_in(lucia, username, WRONG)

    assert len(checks) == 1


def test_simultaneous_failures_are_all_counted(test_database: str, saved_data: None) -> None:
    with psycopg.connect(test_database) as conn:
        set_password(conn, "lucia", PASSWORD)

    def attempt() -> None:
        with psycopg.connect(test_database) as conn:
            log_in(conn, "lucia", WRONG)

    threads = [threading.Thread(target=attempt) for _ in range(MAX_FAILED_LOGINS)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    with psycopg.connect(test_database) as conn:
        assert log_in(conn, "lucia", PASSWORD) is None
