import pytest
from psycopg import Connection

from sales_agent.business.drafts import set_draft_line
from sales_agent.business.orders import Confirmed, Order, confirm_draft, get_order, list_orders
from sales_agent.business.users import User, get_user
from sales_agent.seed import seed_accounts, seed_products


def user_named(conn: Connection, username: str) -> User:
    user = get_user(conn, username)
    assert user is not None
    return user


def place_order(conn: Connection, username: str) -> Order:
    user = user_named(conn, username)
    set_draft_line(conn, user, "LIM-001", 2)
    draft = set_draft_line(conn, user, "ILU-001", 1)
    result = confirm_draft(conn, user, draft.version)
    assert isinstance(result, Confirmed)
    return result.order


@pytest.fixture
def placed(conn: Connection) -> dict[str, Order]:
    """One order from each of these users. Lucía, Diego and Benjamín share a shop; Sofía is in the other one."""
    seed_products(conn)
    seed_accounts(conn)
    return {username: place_order(conn, username) for username in ["lucia", "diego", "benjamin", "sofia"]}


# Who can see whose orders, newest first.
ACCESS = [
    ("lucia", ["lucia"]),
    ("diego", ["diego"]),
    ("benjamin", ["benjamin", "diego", "lucia"]),
    ("sofia", ["sofia"]),
    ("diana", ["sofia"]),
    ("oscar", ["sofia", "benjamin", "diego", "lucia"]),
    ("admin", ["sofia", "benjamin", "diego", "lucia"]),
]


@pytest.mark.parametrize(("viewer", "visible"), ACCESS, ids=[viewer for viewer, _ in ACCESS])
def test_each_role_lists_only_its_orders(
    conn: Connection, placed: dict[str, Order], viewer: str, visible: list[str]
) -> None:
    assert list_orders(conn, user_named(conn, viewer)) == [placed[username] for username in visible]


@pytest.mark.parametrize(("viewer", "visible"), ACCESS, ids=[viewer for viewer, _ in ACCESS])
def test_asking_by_number_follows_the_same_rules(
    conn: Connection, placed: dict[str, Order], viewer: str, visible: list[str]
) -> None:
    user = user_named(conn, viewer)

    for username, order in placed.items():
        assert get_order(conn, user, order.id) == (order if username in visible else None)


def test_order_that_does_not_exist_looks_like_a_forbidden_one(conn: Connection, placed: dict[str, Order]) -> None:
    lucia = user_named(conn, "lucia")

    assert get_order(conn, lucia, 999_999) is None
    assert get_order(conn, lucia, placed["sofia"].id) is None


def test_order_says_who_bought_and_for_which_shop(placed: dict[str, Order]) -> None:
    assert (placed["lucia"].buyer, placed["lucia"].shop) == ("Lucía", "Autoservicio Las Lomas")


def test_limit_keeps_the_newest(conn: Connection, placed: dict[str, Order]) -> None:
    assert list_orders(conn, user_named(conn, "admin"), limit=2) == [placed["sofia"], placed["benjamin"]]


def test_user_without_orders_gets_an_empty_list(conn: Connection) -> None:
    seed_accounts(conn)

    assert list_orders(conn, user_named(conn, "lucia")) == []
