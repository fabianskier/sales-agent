import psycopg

from sales_agent.database import apply_migrations, database_url
from sales_agent.seed import seed_accounts, seed_products


def main() -> None:
    # One transaction: if anything fails, the database stays as it was.
    with psycopg.connect(database_url(), connect_timeout=5) as conn:
        migrations = apply_migrations(conn)
        products = seed_products(conn)
        users = seed_accounts(conn)

    print(f"Migrations applied: {len(migrations)}")
    print(f"Products added: {products}")
    print(f"Users added: {users}")
