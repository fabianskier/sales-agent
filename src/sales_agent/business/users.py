from dataclasses import dataclass
from typing import Literal

from psycopg import Connection
from psycopg.rows import class_row

type Role = Literal["buyer", "owner", "distributor", "admin"]


@dataclass(frozen=True)
class User:
    id: int
    username: str
    name: str
    role: Role
    shop_id: int | None

    @property
    def can_order(self) -> bool:
        """Only people from a shop order. The distributor and the admin look at what others ordered."""
        return self.shop_id is not None

    @property
    def can_chat(self) -> bool:
        """The admin reads the conversations and does not have one."""
        return self.role != "admin"


def add_shop(conn: Connection, name: str, zone: str) -> int:
    """Save a shop in a delivery zone and return its id."""
    row = conn.execute(
        "INSERT INTO shops (name, zone_id) SELECT %s, id FROM delivery_zones WHERE name = %s RETURNING id",
        (name, zone),
    ).fetchone()
    if row is None:
        raise ValueError(f"unknown delivery zone: {zone}")
    shop_id: int = row[0]
    return shop_id


def add_user(conn: Connection, *, username: str, name: str, role: Role, shop_id: int | None) -> User:
    """Save a user and return it with its id. Buyers and owners need a shop; the others must not have one."""
    with conn.cursor(row_factory=class_row(User)) as cur:
        cur.execute(
            """
            INSERT INTO users (username, name, role, shop_id)
            VALUES (%s, %s, %s, %s)
            RETURNING id, username, name, role, shop_id
            """,
            (username, name, role, shop_id),
        )
        user = cur.fetchone()
        assert user is not None  # INSERT ... RETURNING always returns the new row.
        return user


def get_user(conn: Connection, username: str) -> User | None:
    with conn.cursor(row_factory=class_row(User)) as cur:
        cur.execute("SELECT id, username, name, role, shop_id FROM users WHERE username = %s", (username,))
        return cur.fetchone()


def get_shop_name(conn: Connection, shop_id: int) -> str | None:
    row = conn.execute("SELECT name FROM shops WHERE id = %s", (shop_id,)).fetchone()
    return None if row is None else row[0]
