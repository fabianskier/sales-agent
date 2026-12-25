"""What every endpoint needs: a database connection and who is logged in."""

from typing import Annotated

import psycopg
from fastapi import Cookie, Depends, HTTPException, status

from sales_agent.business.users import User
from sales_agent.database import database_url
from sales_agent.login import session_user

COOKIE = "session"

type SessionToken = Annotated[str | None, Cookie(alias=COOKIE)]


def connect(autocommit: bool = False) -> psycopg.Connection:
    """Open a connection for one request.

    Use it with "with" inside the endpoint: that commits before the response leaves. A FastAPI dependency would commit
    after it, and the browser could use a session that is not saved yet. The agent needs autocommit: it waits for Claude
    in the middle, and what it already did must stay saved.
    """
    return psycopg.connect(database_url(), autocommit=autocommit, connect_timeout=5)


def current_user(token: SessionToken = None) -> User:
    """Return who is logged in. This is the only source of identity for the endpoints."""
    if token is not None:
        with connect() as conn:
            user = session_user(conn, token)
        if user is not None:
            return user
    raise HTTPException(status.HTTP_401_UNAUTHORIZED, "not logged in")


type CurrentUser = Annotated[User, Depends(current_user)]
