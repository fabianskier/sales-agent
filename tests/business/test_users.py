import pytest
from psycopg import Connection
from psycopg.errors import CheckViolation, ForeignKeyViolation, UniqueViolation

from sales_agent.business.users import Role, add_shop, add_user, get_user


def test_saves_and_reads_a_buyer(conn: Connection) -> None:
    shop_id = add_shop(conn, "Autoservicio Las Lomas", zone="Luque")

    buyer = add_user(conn, username="lucia", name="Lucía", role="buyer", shop_id=shop_id)

    assert buyer.role == "buyer"
    assert buyer.shop_id == shop_id
    assert get_user(conn, "lucia") == buyer


def test_admin_has_no_shop(conn: Connection) -> None:
    admin = add_user(conn, username="admin", name="Admin", role="admin", shop_id=None)

    assert admin.shop_id is None


def test_unknown_username_returns_none(conn: Connection) -> None:
    assert get_user(conn, "nobody") is None


@pytest.mark.parametrize("role", ["buyer", "owner"])
def test_shop_users_need_a_shop(conn: Connection, role: Role) -> None:
    with pytest.raises(CheckViolation):
        add_user(conn, username="lucia", name="Lucía", role=role, shop_id=None)


def test_admin_cannot_belong_to_a_shop(conn: Connection) -> None:
    shop_id = add_shop(conn, "Autoservicio Las Lomas", zone="Luque")

    with pytest.raises(CheckViolation):
        add_user(conn, username="admin", name="Admin", role="admin", shop_id=shop_id)


def test_shop_must_exist(conn: Connection) -> None:
    with pytest.raises(ForeignKeyViolation):
        add_user(conn, username="lucia", name="Lucía", role="buyer", shop_id=999_999)


def test_username_is_unique(conn: Connection) -> None:
    add_user(conn, username="admin", name="Admin", role="admin", shop_id=None)

    with pytest.raises(UniqueViolation):
        add_user(conn, username="admin", name="Other", role="admin", shop_id=None)


def test_username_must_be_lowercase(conn: Connection) -> None:
    with pytest.raises(CheckViolation):
        add_user(conn, username="Admin", name="Admin", role="admin", shop_id=None)


def test_shop_needs_a_known_zone(conn: Connection) -> None:
    with pytest.raises(ValueError, match="zone"):
        add_shop(conn, "Autoservicio Las Lomas", zone="Marte")
