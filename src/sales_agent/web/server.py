"""The HTTP server that the screens in web/ talk to."""

from dataclasses import dataclass
from typing import Annotated
from urllib.parse import urlsplit

import psycopg
import uvicorn
from fastapi import Cookie, Depends, FastAPI, HTTPException, Request, Response, status

from sales_agent.business.users import Role, User, get_shop_name
from sales_agent.database import database_url
from sales_agent.login import SESSION_LENGTH, log_in, log_out, session_user

COOKIE = "session"

type SessionToken = Annotated[str | None, Cookie(alias=COOKIE)]


@dataclass(frozen=True)
class Credentials:
    username: str
    password: str


@dataclass(frozen=True)
class Me:
    """What the screen knows about who is logged in."""

    username: str
    name: str
    role: Role
    shop: str | None


def connect() -> psycopg.Connection:
    """Open a connection for one request.

    Use it with "with" inside the endpoint: that commits before the response leaves. A FastAPI dependency would commit
    after it, and the browser could use a session that is not saved yet.
    """
    return psycopg.connect(database_url(), connect_timeout=5)


def reject_other_sites(request: Request) -> None:
    """Refuse changes that another website asks for from the customer's browser (CSRF)."""
    if request.method in ("GET", "HEAD", "OPTIONS"):
        return
    site = request.headers.get("sec-fetch-site")
    if site is not None:
        allowed = site == "same-origin"
    else:  # Older browsers, or a page without HTTPS.
        origin = request.headers.get("origin", "")
        allowed = urlsplit(origin).netloc == request.headers.get("host") if origin else False
    if not allowed:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "request from another site")


def current_user(token: SessionToken = None) -> User:
    """Return who is logged in. This is the only source of identity for the endpoints."""
    if token is not None:
        with connect() as conn:
            user = session_user(conn, token)
        if user is not None:
            return user
    raise HTTPException(status.HTTP_401_UNAUTHORIZED, "not logged in")


app = FastAPI(title="sales-agent", dependencies=[Depends(reject_other_sites)])


@app.post("/api/login")
def login(credentials: Credentials, request: Request, response: Response) -> Me:
    with connect() as conn:
        token = log_in(conn, credentials.username, credentials.password)
        user = None if token is None else session_user(conn, token)
        me = None if user is None else _me(conn, user)
    if token is None or me is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "login not accepted")

    response.set_cookie(
        COOKIE,
        token,
        max_age=int(SESSION_LENGTH.total_seconds()),
        httponly=True,  # JavaScript cannot read it.
        samesite="lax",
        # Only travels by HTTPS, except on this computer, where there is none.
        secure=request.url.hostname not in ("localhost", "127.0.0.1"),
    )
    return me


@app.get("/api/me")
def me(user: Annotated[User, Depends(current_user)]) -> Me:
    with connect() as conn:
        return _me(conn, user)


@app.post("/api/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(response: Response, token: SessionToken = None) -> None:
    if token is not None:
        with connect() as conn:
            log_out(conn, token)
    response.delete_cookie(COOKIE)


def _me(conn: psycopg.Connection, user: User) -> Me:
    shop = None if user.shop_id is None else get_shop_name(conn, user.shop_id)
    return Me(user.username, user.name, user.role, shop)


def main() -> None:
    uvicorn.run(app, host="127.0.0.1", port=8000)
