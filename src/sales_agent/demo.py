"""Fill the demo's own database: accounts that can log in, and past conversations with their orders.

The orders and what the tools answered come from the real code. Only what each person says is written here.
"""

import json
import os
from collections.abc import Callable
from dataclasses import dataclass, replace
from datetime import datetime, timedelta
from decimal import Decimal
from typing import Any

import psycopg
from psycopg import Connection
from psycopg.conninfo import conninfo_to_dict

from sales_agent.agent.tools import day_with_name, run_tool
from sales_agent.business import deliveries
from sales_agent.business.drafts import get_draft
from sales_agent.business.orders import Confirmed, confirm_draft
from sales_agent.business.products import get_product
from sales_agent.business.users import User, get_user
from sales_agent.database import apply_migrations, database_url
from sales_agent.login import set_password
from sales_agent.seed import PRODUCTS, seed_accounts, seed_products
from sales_agent.web import conversations
from sales_agent.web.conversations import Entry, Step
from sales_agent.web.views import order_view

USERS = ("lucia", "benjamin", "diego", "diana", "sofia", "oscar", "admin")


type Bought = tuple[str, int, str]  # Product code, quantity and unit.


@dataclass(frozen=True)
class PastOrder:
    username: str
    days_ago: int
    hour: int
    bought: tuple[Bought, ...]
    message: str = ""  # Empty when the conversation would be older than 30 days, because those are deleted.


@dataclass(frozen=True)
class PastQuestion:
    """A conversation without an order. The answer is written with what the tool returned."""

    username: str
    hours_ago: int
    message: str
    tool: str
    tool_input: dict[str, object]
    answer: Callable[[dict[str, Any]], str]


# Eight for each person who buys, from the oldest to the newest.
PAST_ORDERS = (
    PastOrder("lucia", 57, 9, (("LIM-001", 2, "box"), ("LIM-003", 10, "unit"))),
    PastOrder("diana", 55, 10, (("ALB-001", 1, "box"), ("ILU-001", 20, "unit"))),
    PastOrder("benjamin", 54, 11, (("LIM-002", 3, "box"),)),
    PastOrder("sofia", 52, 15, (("ILU-002", 1, "box"),)),
    PastOrder("diego", 51, 8, (("GOL-001", 1, "box"),)),
    PastOrder("lucia", 48, 10, (("ILU-001", 30, "unit"), ("LIM-002", 1, "box"))),
    PastOrder("benjamin", 46, 9, (("LIM-003", 2, "box"), ("GOL-001", 12, "unit"))),
    PastOrder("diana", 45, 14, (("ALB-002", 3, "unit"), ("ALB-001", 5, "unit"))),
    PastOrder("sofia", 43, 11, (("ALB-001", 2, "box"),)),
    PastOrder("diego", 41, 16, (("LIM-001", 1, "box"), ("LIM-003", 1, "box"))),
    PastOrder("lucia", 39, 9, (("GOL-001", 24, "unit"),)),
    PastOrder("benjamin", 37, 10, (("ILU-001", 1, "box"), ("LIM-001", 3, "box"))),
    PastOrder("diana", 36, 8, (("ILU-001", 1, "box"),)),
    PastOrder("sofia", 34, 13, (("ALB-002", 1, "box"), ("ILU-001", 50, "unit"))),
    PastOrder("diego", 33, 10, (("LIM-002", 2, "box"),)),
    PastOrder("lucia", 28, 9, (("LIM-001", 3, "box"),), "Mandame 3 cajas de lavandina de 1 litro"),
    PastOrder("diana", 28, 11, (("ALB-001", 1, "box"),), "Necesito una caja de baldes de albañil"),
    PastOrder("benjamin", 27, 10, (("LIM-003", 2, "box"),), "Quiero 2 cajas de jabón en polvo"),
    PastOrder("sofia", 26, 9, (("ILU-002", 1, "box"),), "Una caja de focos de luz cálida"),
    PastOrder("diego", 25, 17, (("GOL-001", 12, "unit"),), "Mandame 12 caramelos de frutilla sueltos"),
    PastOrder(
        "lucia",
        22,
        10,
        (("LIM-002", 2, "box"), ("LIM-003", 10, "unit")),
        "2 cajas de lavandina de 5 litros y 10 jabones en polvo sueltos",
    ),
    PastOrder(
        "diana",
        21,
        15,
        (("ALB-002", 2, "unit"), ("ALB-001", 4, "unit")),
        "Mandame 2 cucharas de albañil y 4 baldes, sueltos",
    ),
    PastOrder("benjamin", 20, 9, (("GOL-001", 1, "box"),), "Una caja de caramelos de frutilla"),
    PastOrder("sofia", 19, 8, (("ALB-001", 3, "box"),), "Necesito 3 cajas de baldes"),
    PastOrder("diego", 18, 11, (("LIM-001", 1, "box"),), "Una caja de lavandina de 1 litro"),
    PastOrder("lucia", 15, 10, (("ILU-001", 40, "unit"),), "Mandame 40 focos de luz blanca sueltos"),
    PastOrder("diana", 14, 9, (("ILU-001", 2, "box"),), "Dos cajas de focos de luz blanca"),
    PastOrder(
        "benjamin",
        13,
        16,
        (("LIM-002", 4, "box"), ("LIM-003", 1, "box")),
        "4 cajas de lavandina de 5 litros y una caja de jabón en polvo",
    ),
    PastOrder("sofia", 12, 14, (("ALB-002", 1, "box"),), "Mandame una caja de cucharas de albañil"),
    PastOrder("diego", 11, 9, (("ILU-002", 25, "unit"),), "Quiero 25 focos de luz cálida sueltos"),
    PastOrder("lucia", 8, 9, (("GOL-001", 1, "box"),), "Una caja de caramelos de frutilla, por favor"),
    PastOrder("diana", 7, 10, (("ALB-001", 2, "box"),), "Mandame 2 cajas de baldes de albañil"),
    PastOrder("benjamin", 6, 11, (("LIM-002", 2, "box"),), "2 cajas de lavandina de 5 litros"),
    PastOrder("sofia", 5, 10, (("ILU-001", 60, "unit"),), "Necesito 60 focos de luz blanca sueltos"),
    PastOrder(
        "diego",
        4,
        15,
        (("LIM-001", 2, "box"), ("LIM-003", 1, "box")),
        "Mandame 2 cajas de lavandina de 1 litro y una de jabón en polvo",
    ),
    PastOrder("lucia", 3, 9, (("ILU-001", 1, "box"),), "Una caja de focos de luz blanca"),
    PastOrder("sofia", 3, 11, (("ALB-001", 5, "unit"),), "Mandame 5 baldes sueltos"),
    PastOrder("diego", 2, 10, (("LIM-003", 10, "unit"),), "10 jabones en polvo sueltos"),
    PastOrder(
        "diana", 2, 14, (("ALB-001", 1, "box"), ("ALB-002", 3, "unit")), "Una caja de baldes y 3 cucharas sueltas"
    ),
    PastOrder("benjamin", 1, 9, (("ILU-002", 1, "box"),), "Mandame una caja de focos de luz cálida"),
)

# What the agent looks up for each product.
SEARCHES = {
    "LIM-001": "lavandina 1 L",
    "LIM-002": "lavandina 5 L",
    "LIM-003": "jabón en polvo",
    "ALB-001": "balde",
    "ALB-002": "cuchara",
    "ILU-001": "foco luz blanca",
    "ILU-002": "foco luz cálida",
    "GOL-001": "caramelo frutilla",
}


def _guaranies(amount: int) -> str:
    return f"{amount:,}".replace(",", ".") + " Gs"


def _tell_total(sales: dict[str, Any]) -> str:
    return f"En los últimos 30 días hubo {sales['orders']} pedidos, por {_guaranies(sales['total_gs'])} en total."


def _tell_best_shop(sales: dict[str, Any]) -> str:
    first, second = sales["by_shop"][:2]
    return (
        f"En los últimos 30 días, el que más compró fue {first['name']}: {first['orders']} pedidos por "
        f"{_guaranies(first['total_gs'])}. Le sigue {second['name']}, con {_guaranies(second['total_gs'])}."
    )


def _tell_best_product(sales: dict[str, Any]) -> str:
    best = sales["by_product"][0]
    return (
        f"Contando todos los pedidos, el que más plata dejó es {best['name']}: {best['units']} unidades por "
        f"{_guaranies(best['total_gs'])}."
    )


def _tell_last_order(found: dict[str, Any]) -> str:
    order = found["orders"][0]
    lines = " y ".join(f"{line['units']} unidades de {line['name']}" for line in order["lines"])
    return (
        f"El último pedido de {order['buyer']} es el N.º {order['order_number']}: {lines}. "
        f"El total fue {_guaranies(order['total_gs'])}."
    )


def _offer_other_candy(found: dict[str, Any]) -> str:
    return "De menta no queda stock. Sí hay Caramelo Dulzeta frutilla 400 g. ¿Querés que agregue alguno?"


PAST_QUESTIONS = (
    PastQuestion(
        "lucia", 9 * 24, "¿Tenés caramelos de menta?", "search_products", {"text": "caramelo"}, _offer_other_candy
    ),
    PastQuestion(
        "oscar", 5, "¿Cuánto vendimos en los últimos 30 días?", "sum_sales", {"period": "last_30_days"}, _tell_total
    ),
    PastQuestion("oscar", 4, "¿Qué comercio compra más?", "sum_sales", {"period": "last_30_days"}, _tell_best_shop),
    PastQuestion(
        "oscar", 3, "¿Cuál es el producto que más se vende?", "sum_sales", {"period": "all"}, _tell_best_product
    ),
    PastQuestion("oscar", 2, "¿Qué pidió Diana la última vez?", "list_orders", {"name": "Diana"}, _tell_last_order),
)


def add_demo_data(conn: Connection, password: str) -> None:
    """Add everything the demo shows. If the past chats are already there, only change the passwords."""
    seed_products(conn)
    seed_accounts(conn)
    for username in USERS:
        set_password(conn, username, password)
    row = conn.execute("SELECT count(*) FROM conversations").fetchone()
    if row == (0,):
        now = deliveries.current_time()
        for past in PAST_ORDERS:
            _add_past_order(conn, past, now)
        for question in PAST_QUESTIONS:
            _add_past_question(conn, question, now)


def _add_past_order(conn: Connection, past: PastOrder, now: datetime) -> None:
    user = _find_user(conn, past.username)
    minute = 7 * past.days_ago % 60  # So they do not all happen on the hour.
    moment = (now - timedelta(days=past.days_ago)).replace(hour=past.hour, minute=minute, second=0, microsecond=0)
    delivery = deliveries.next_delivery(deliveries.get_schedule(conn, user), moment)

    steps, bought = [], []
    for code, quantity, unit in past.bought:
        product = get_product(conn, code)
        assert product is not None
        steps.append(_run(conn, user, "search_products", {"text": SEARCHES[code]}))
        added = _run(conn, user, "set_draft_line", {"code": code, "quantity": quantity, "unit": unit})
        # The code gave today's first delivery. On that day it was another one.
        draft = json.loads(added.output) | {"delivery_date": day_with_name(delivery)}
        steps.append(replace(added, output=json.dumps(draft, ensure_ascii=False)))
        bought.append(f"{quantity} {_unit_name(quantity, unit)} de {product.name}")

    confirmation = confirm_draft(conn, user, get_draft(conn, user).version)
    assert isinstance(confirmation, Confirmed)
    order = replace(order_view(conn, confirmation.order), delivery_date=delivery)
    conn.execute(
        "UPDATE orders SET created_at = %s, delivery_date = %s WHERE id = %s", (moment, delivery, order.number)
    )
    # The warehouse buys again after each order.
    for product in PRODUCTS:
        conn.execute("UPDATE products SET stock_units = %s WHERE code = %s", (product.stock_units, product.code))

    if past.message:
        answer = f"Armé la nota de pedido con {' y '.join(bought)}. El total es {_guaranies(order.total)}."
        entries = [Entry("customer", past.message), Entry("agent", answer, steps), Entry("order", order=order)]
        _save(conn, user, entries, moment)


def _add_past_question(conn: Connection, question: PastQuestion, now: datetime) -> None:
    user = _find_user(conn, question.username)
    step = _run(conn, user, question.tool, question.tool_input)
    entries = [Entry("customer", question.message), Entry("agent", question.answer(json.loads(step.output)), [step])]
    _save(conn, user, entries, now - timedelta(hours=question.hours_ago))


def _find_user(conn: Connection, username: str) -> User:
    user = get_user(conn, username)
    assert user is not None  # seed_accounts has just added them.
    return user


def _run(conn: Connection, user: User, tool: str, tool_input: dict[str, object]) -> Step:
    result = run_tool(conn, user, tool, tool_input)
    assert not result.is_error, result.content
    return Step(tool, tool_input, result.content, result.is_error)


def _unit_name(quantity: int, unit: str) -> str:
    if unit == "box":
        return "caja" if quantity == 1 else "cajas"
    return "unidad" if quantity == 1 else "unidades"


def _save(conn: Connection, user: User, entries: list[Entry], moment: datetime) -> None:
    conversation = conversations.start(conn, user, setup_hash="demo")
    conversations.save(conn, conversation, [], entries, Decimal(0))
    conversations.close(conn, user)
    conn.execute("UPDATE conversations SET updated_at = %s WHERE id = %s", (moment, conversation.id))


def main() -> None:
    url = database_url()
    # These accounts share a password that is printed on the screen, so they must never reach another database.
    if conninfo_to_dict(url).get("dbname") != "sales_agent_demo":
        raise SystemExit("setup-demo only works with a database called sales_agent_demo. To start the demo: ./demo")
    password = os.environ.get("DEMO_PASSWORD")
    if not password:
        raise SystemExit("DEMO_PASSWORD is missing. To start the demo: ./demo")
    with psycopg.connect(url, connect_timeout=5) as conn:
        apply_migrations(conn)
        add_demo_data(conn, password)
    print("The demo data is ready.")
