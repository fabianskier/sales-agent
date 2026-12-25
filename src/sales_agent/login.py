"""Check passwords and remember who is logged in.

The caller must commit after every call, also when the login fails: that is how failed attempts are counted.
"""

import hashlib
import secrets
import unicodedata
from datetime import timedelta

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from psycopg import Connection
from psycopg.rows import class_row

from sales_agent.business.users import User

MIN_PASSWORD_LENGTH = 15
MAX_PASSWORD_LENGTH = 128
SESSION_LENGTH = timedelta(hours=12)
MAX_FAILED_LOGINS = 5
LOCK_LENGTH = timedelta(minutes=15)

HASHER = PasswordHasher()  # Argon2id
# Checked when there is no real hash to check, so that the time taken does not reveal which usernames exist.
NOBODYS_HASH = HASHER.hash(secrets.token_urlsafe())


def set_password(conn: Connection, username: str, password: str) -> None:
    """Change a password, close the user's sessions and forget their failed logins."""
    if not MIN_PASSWORD_LENGTH <= len(password) <= MAX_PASSWORD_LENGTH:
        raise ValueError(f"the password must have {MIN_PASSWORD_LENGTH} to {MAX_PASSWORD_LENGTH} characters")
    row = conn.execute(
        """
        UPDATE users SET password_hash = %s, failed_logins = 0, last_failed_login = NULL
        WHERE username = %s
        RETURNING id
        """,
        (HASHER.hash(_to_bytes(password)), username),
    ).fetchone()
    if row is None:
        raise ValueError(f"unknown user: {username}")
    conn.execute("DELETE FROM sessions WHERE user_id = %s", row)


def log_in(conn: Connection, username: str, password: str) -> str | None:
    """Open a session and return its token, or None if the login is not accepted.

    None does not say why: unknown user, wrong password or too many attempts. The screen must not say it either.
    """
    username = username.strip().lower()
    row = None
    if username.isprintable():  # Postgres rejects some of the characters that are not.
        # The lock makes simultaneous attempts on one user wait, so that all of them are counted.
        row = conn.execute(
            """
            SELECT id, password_hash,
                   coalesce(last_failed_login > now() - %s, false) AS failed_recently, failed_logins
            FROM users WHERE username = %s
            FOR NO KEY UPDATE
            """,
            (LOCK_LENGTH, username),
        ).fetchone()
    user_id, password_hash, failed_recently, failed_logins = row or (None, None, False, 0)

    is_right = _matches(password_hash or NOBODYS_HASH, password)
    if user_id is None or password_hash is None:
        return None
    if failed_recently and failed_logins >= MAX_FAILED_LOGINS:
        return None
    if not is_right:
        conn.execute(
            "UPDATE users SET failed_logins = %s, last_failed_login = now() WHERE id = %s",
            (failed_logins + 1 if failed_recently else 1, user_id),
        )
        return None

    conn.execute("UPDATE users SET failed_logins = 0, last_failed_login = NULL WHERE id = %s", (user_id,))
    conn.execute("DELETE FROM sessions WHERE user_id = %s AND expires_at <= now()", (user_id,))
    token = secrets.token_urlsafe(32)
    conn.execute(
        "INSERT INTO sessions (token_hash, user_id, expires_at) VALUES (%s, %s, now() + %s)",
        (_token_hash(token), user_id, SESSION_LENGTH),
    )
    return token


def session_user(conn: Connection, token: str) -> User | None:
    """Return who opened this session, or None if it does not exist, was closed or has expired."""
    with conn.cursor(row_factory=class_row(User)) as cur:
        cur.execute(
            """
            SELECT users.id, username, name, role, shop_id
            FROM sessions JOIN users ON users.id = user_id
            WHERE token_hash = %s AND expires_at > now()
            """,
            (_token_hash(token),),
        )
        return cur.fetchone()


def log_out(conn: Connection, token: str) -> None:
    conn.execute("DELETE FROM sessions WHERE token_hash = %s", (_token_hash(token),))


def _matches(password_hash: str, password: str) -> bool:
    if len(password) > MAX_PASSWORD_LENGTH:
        password = ""  # Never valid. Do not spend time on a huge text.
    try:
        return HASHER.verify(password_hash, _to_bytes(password))
    except VerifyMismatchError:
        return False


def _to_bytes(password: str) -> bytes:
    """Give the same bytes for "ñ" however the keyboard sends it: as one character or as "n" plus "~"."""
    return unicodedata.normalize("NFC", password).encode("utf-8", "surrogatepass")


def _token_hash(token: str) -> bytes:
    # A fast hash is enough here: the token is random, so it cannot be guessed like a password.
    return hashlib.sha256(token.encode("utf-8", "surrogatepass")).digest()
