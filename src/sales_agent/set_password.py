import argparse
from getpass import getpass

import psycopg

from sales_agent.database import database_url
from sales_agent.login import set_password


def main() -> None:
    parser = argparse.ArgumentParser(description="Set the password of a user.")
    parser.add_argument("username")
    username = parser.parse_args().username

    # Typed, not an argument: arguments stay in the shell history.
    password = getpass("New password: ")
    if getpass("Again: ") != password:
        raise SystemExit("The passwords are different. Nothing changed.")
    try:
        with psycopg.connect(database_url(), connect_timeout=5) as conn:
            set_password(conn, username, password)
    except ValueError as error:
        raise SystemExit(f"Nothing changed: {error}") from None
    print(f"Password saved for {username}.")
