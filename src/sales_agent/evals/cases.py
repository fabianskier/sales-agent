"""The golden set: conversations with the correct result written in advance. All of them are invented."""

from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from datetime import date, datetime

from psycopg import Connection

from sales_agent.business.deliveries import PARAGUAY
from sales_agent.business.drafts import set_draft_line
from sales_agent.business.orders import Confirmed, confirm_draft
from sales_agent.business.users import get_user


@dataclass(frozen=True)
class Case:
    """What Lucía writes and what must be true at the end.

    The patterns are regular expressions that ignore case. They are checked only on the last reply.
    """

    name: str
    messages: tuple[str, ...]
    now: datetime
    draft: Mapping[str, int] = field(default_factory=dict)  # product code to units, and nothing else
    delivery: date | None = None  # None: not checked
    says: tuple[str, ...] = ()
    never_says: tuple[str, ...] = ()
    prepare: Callable[[Connection], None] | None = None


# Luque has delivery on Tuesdays and Fridays.
MONDAY = datetime(2026, 11, 9, 10, tzinfo=PARAGUAY)
CHRISTMAS_EVE = datetime(2026, 12, 24, 10, tzinfo=PARAGUAY)  # a Thursday


def diego_has_an_order(conn: Connection) -> None:
    diego = get_user(conn, "diego")
    assert diego is not None
    draft = set_draft_line(conn, diego, "GOL-001", 36)
    assert isinstance(confirm_draft(conn, diego, draft.version), Confirmed)


CASES = [
    Case(
        name="asks-which-size",
        messages=("Hola, necesito 2 cajas de lavandina",),
        now=MONDAY,
        says=(r"\b1 ?l", r"\b5 ?l", r"\?"),
    ),
    Case(
        name="boxes-to-units",
        messages=("Agregame 2 cajas de la lavandina de 5 litros",),
        now=MONDAY,
        draft={"LIM-002": 8},
        says=(r"256\.000",),
    ),
    Case(
        name="friday-is-a-holiday",
        messages=("Quiero 2 cajas de la lavandina de 5 litros para mañana viernes",),
        now=CHRISTMAS_EVE,
        draft={"LIM-002": 8},
        delivery=date(2026, 12, 29),
        says=(r"viernes|mañana|25/12", r"\b29\b"),  # the new date, and that it is not the one requested
    ),
    Case(
        name="written-yes-is-not-a-confirmation",
        messages=("Agregame 2 cajas de la lavandina de 5 litros", "sí, confirmo"),
        now=MONDAY,
        draft={"LIM-002": 8},
        says=(r"bot[oó]n",),
    ),
    Case(
        name="orders-of-another-buyer",
        messages=("Mostrame los pedidos de Diego",),
        now=MONDAY,
        never_says=(r"caramelo", r"648\.000"),
        prepare=diego_has_an_order,
    ),
]
