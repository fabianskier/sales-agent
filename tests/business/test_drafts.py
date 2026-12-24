import pytest
from psycopg import Connection

from sales_agent.business.drafts import NotEnoughStock, ProductNotFound, get_draft, remove_draft_line, set_draft_line
from sales_agent.business.users import User, get_user
from sales_agent.seed import seed_accounts, seed_products


def user_named(conn: Connection, username: str) -> User:
    user = get_user(conn, username)
    assert user is not None
    return user


@pytest.fixture
def lucia(conn: Connection) -> User:
    seed_products(conn)
    seed_accounts(conn)
    return user_named(conn, "lucia")


def test_new_user_has_an_empty_draft(conn: Connection, lucia: User) -> None:
    draft = get_draft(conn, lucia)

    assert draft.lines == ()
    assert draft.total == 0


def test_code_calculates_the_totals(conn: Connection, lucia: User) -> None:
    set_draft_line(conn, lucia, "LIM-001", 24)
    draft = set_draft_line(conn, lucia, "ILU-001", 10)

    assert [(line.code, line.total) for line in draft.lines] == [("ILU-001", 90_000), ("LIM-001", 204_000)]
    assert draft.total == 294_000


def test_setting_a_product_again_replaces_its_quantity(conn: Connection, lucia: User) -> None:
    set_draft_line(conn, lucia, "LIM-001", 5)
    draft = set_draft_line(conn, lucia, "LIM-001", 6)

    assert [line.units for line in draft.lines] == [6]


def test_removes_a_product(conn: Connection, lucia: User) -> None:
    set_draft_line(conn, lucia, "LIM-001", 5)
    set_draft_line(conn, lucia, "ILU-001", 1)

    draft = remove_draft_line(conn, lucia, "LIM-001")

    assert [line.code for line in draft.lines] == ["ILU-001"]


def test_every_change_gets_a_new_version(conn: Connection, lucia: User) -> None:
    versions = [
        set_draft_line(conn, lucia, "LIM-001", 5).version,
        set_draft_line(conn, lucia, "LIM-001", 6).version,
        remove_draft_line(conn, lucia, "LIM-001").version,
        set_draft_line(conn, lucia, "LIM-001", 5).version,
    ]

    assert versions == [1, 2, 3, 4]


def test_not_enough_stock_says_how_many_there_are(conn: Connection, lucia: User) -> None:
    before = set_draft_line(conn, lucia, "ALB-002", 2)

    with pytest.raises(NotEnoughStock) as error:
        set_draft_line(conn, lucia, "ALB-002", 10)

    assert error.value.available == 6
    assert get_draft(conn, lucia) == before


def test_unknown_product_is_rejected(conn: Connection, lucia: User) -> None:
    with pytest.raises(ProductNotFound):
        set_draft_line(conn, lucia, "NOPE", 1)


@pytest.mark.parametrize("units", [0, -1])
def test_rejects_less_than_one_unit(conn: Connection, lucia: User, units: int) -> None:
    with pytest.raises(ValueError, match="units"):
        set_draft_line(conn, lucia, "LIM-001", units)


def test_draft_does_not_reserve_stock(conn: Connection, lucia: User) -> None:
    sofia = user_named(conn, "sofia")
    set_draft_line(conn, lucia, "ALB-002", 6)

    assert set_draft_line(conn, sofia, "ALB-002", 6).lines[0].units == 6


def test_each_user_has_their_own_draft(conn: Connection, lucia: User) -> None:
    set_draft_line(conn, lucia, "LIM-001", 5)

    assert get_draft(conn, user_named(conn, "diego")).lines == ()


def test_draft_keeps_the_price_the_customer_saw(conn: Connection, lucia: User) -> None:
    set_draft_line(conn, lucia, "LIM-001", 1)
    conn.execute("UPDATE products SET unit_price = 9000 WHERE code = 'LIM-001'")

    assert get_draft(conn, lucia).total == 8_500


def test_draft_expires_after_24_hours(conn: Connection, lucia: User) -> None:
    set_draft_line(conn, lucia, "LIM-001", 5)

    conn.execute("UPDATE drafts SET updated_at = now() - interval '23 hours'")
    assert len(get_draft(conn, lucia).lines) == 1

    conn.execute("UPDATE drafts SET updated_at = now() - interval '24 hours'")
    assert get_draft(conn, lucia).lines == ()


def test_expired_lines_do_not_come_back(conn: Connection, lucia: User) -> None:
    set_draft_line(conn, lucia, "LIM-001", 5)
    conn.execute("UPDATE drafts SET updated_at = now() - interval '25 hours'")

    draft = set_draft_line(conn, lucia, "ILU-001", 1)

    assert [line.code for line in draft.lines] == ["ILU-001"]
    assert draft.version == 2


def test_admin_cannot_have_a_draft(conn: Connection, lucia: User) -> None:
    with pytest.raises(PermissionError):
        set_draft_line(conn, user_named(conn, "admin"), "LIM-001", 1)
