from psycopg import Connection

from sales_agent.business.products import Product, add_product, get_product
from sales_agent.business.users import add_shop, add_user, get_user

# Invented products. Similar names are deliberate: the agent will have to ask which one the customer wants.
PRODUCTS = [
    Product("LIM-001", "Lavandina Brisol 1 L", "cleaning", 8_500, 12, 240),
    Product("LIM-002", "Lavandina Brisol 5 L", "cleaning", 32_000, 4, 40),
    Product("LIM-003", "Jabón en polvo Brisol 800 g", "cleaning", 14_000, 25, 150),
    Product("ALB-001", "Balde de albañil Kargo 12 L", "building", 22_000, 10, 60),
    Product("ALB-002", "Cuchara de albañil Kargo 8 pulgadas", "building", 35_000, 6, 6),
    Product("ILU-001", "Foco LED Lumbra 9 W luz blanca", "lighting", 9_000, 100, 500),
    Product("ILU-002", "Foco LED Lumbra 9 W luz cálida", "lighting", 9_000, 100, 300),
    Product("GOL-001", "Caramelo Dulzeta frutilla 400 g", "sweets", 18_000, 36, 180),
    Product("GOL-002", "Caramelo Dulzeta menta 400 g", "sweets", 18_000, 36, 0),
]


def seed_products(conn: Connection) -> int:
    """Add the example products that are missing and return how many were added. Existing ones are not changed."""
    added = 0
    for product in PRODUCTS:
        if get_product(conn, product.code) is None:
            add_product(conn, product)
            added += 1
    return added


def seed_accounts(conn: Connection) -> int:
    """Add two example shops and their users, plus the owner of the distributor and an admin, and return how many users were added.

    Do nothing if they were already added.
    """
    if get_user(conn, "admin") is not None:
        return 0

    lomas = add_shop(conn, "Autoservicio Las Lomas", zone="Luque")
    obrador = add_shop(conn, "Ferretería El Obrador", zone="San Lorenzo")
    users = [
        add_user(conn, username="benjamin", name="Benjamín", role="owner", shop_id=lomas),
        add_user(conn, username="lucia", name="Lucía", role="buyer", shop_id=lomas),
        add_user(conn, username="diego", name="Diego", role="buyer", shop_id=lomas),
        add_user(conn, username="diana", name="Diana", role="owner", shop_id=obrador),
        add_user(conn, username="sofia", name="Sofía", role="buyer", shop_id=obrador),
        add_user(conn, username="oscar", name="Oscar", role="distributor", shop_id=None),
        add_user(conn, username="admin", name="Administración", role="admin", shop_id=None),
    ]
    return len(users)
