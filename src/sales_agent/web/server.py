"""The HTTP server that the screens in web/ talk to."""

import os
from dataclasses import dataclass
from urllib.parse import urlsplit

import psycopg
import uvicorn
from fastapi import Depends, FastAPI, HTTPException, Request, Response, status
from fastapi.responses import JSONResponse
from psycopg.errors import LockNotAvailable

from sales_agent.business.users import Role, User, get_shop_name
from sales_agent.database import apply_migrations
from sales_agent.login import SESSION_LENGTH, log_in, log_out, session_user
from sales_agent.web import all_chats, chat, ordering, orders
from sales_agent.web.session import COOKIE, CurrentUser, SessionToken, connect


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


app = FastAPI(title="sales-agent", lifespan=chat.lifespan, dependencies=[Depends(reject_other_sites)])
app.include_router(ordering.router)
app.include_router(orders.router)
app.include_router(chat.router)
app.include_router(all_chats.router)
if web_dir := os.environ.get("WEB_DIR"):
    # The built screens. While developing, Vite serves them instead.
    app.frontend("/", directory=web_dir)


@app.exception_handler(PermissionError)
def not_allowed(request: Request, error: PermissionError) -> JSONResponse:
    return JSONResponse({"detail": "not allowed"}, status.HTTP_403_FORBIDDEN)


@app.exception_handler(LockNotAvailable)
def busy(request: Request, error: LockNotAvailable) -> JSONResponse:
    """Another customer is confirming the same products. Nothing was saved, so trying again is safe."""
    return JSONResponse({"detail": "busy"}, status.HTTP_503_SERVICE_UNAVAILABLE)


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
def me(user: CurrentUser) -> Me:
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
    # Without this, new code would fail against yesterday's tables.
    with connect() as conn:
        apply_migrations(conn)
    if not os.environ.get("ANTHROPIC_API_KEY"):
        print("Falta ANTHROPIC_API_KEY: el chat queda en pausa. Para usarlo: uv run --env-file .env web")
    uvicorn.run(app, host="127.0.0.1", port=8000)
