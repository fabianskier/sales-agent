import pytest
from fastapi.testclient import TestClient

PASSWORD = "una clave de señora"


def log_in(client: TestClient, username: str) -> None:
    assert client.post("/api/login", json={"username": username, "password": PASSWORD}).status_code == 200


def place_order(client: TestClient, username: str) -> int:
    log_in(client, username)
    draft = client.put("/api/draft/lines/LIM-001", json={"quantity": 1, "unit": "box"}).json()
    number: int = client.post("/api/draft/confirm", json={"version": draft["version"]}).json()["order"]["number"]
    return number


@pytest.fixture
def placed(client: TestClient) -> dict[str, int]:
    """Lucía and Diego buy for the same shop, and Sofía for another one."""
    return {username: place_order(client, username) for username in ("lucia", "diego", "sofia")}


@pytest.mark.parametrize(
    ("username", "visible"),
    [
        ("lucia", ["lucia"]),
        ("benjamin", ["diego", "lucia"]),  # The owner of their shop.
        ("diana", ["sofia"]),
        ("oscar", ["sofia", "diego", "lucia"]),  # The owner of the distributor.
        ("admin", ["sofia", "diego", "lucia"]),
    ],
)
def test_each_person_sees_only_their_orders(
    client: TestClient, placed: dict[str, int], username: str, visible: list[str]
) -> None:
    log_in(client, username)

    numbers = [order["number"] for order in client.get("/api/orders").json()]

    assert numbers == [placed[buyer] for buyer in visible]
    for buyer, number in placed.items():
        expected = 200 if buyer in visible else 404
        assert client.get(f"/api/orders/{number}").status_code == expected


def test_the_list_says_who_ordered_and_the_order_has_its_lines(client: TestClient, placed: dict[str, int]) -> None:
    log_in(client, "admin")

    summary = client.get("/api/orders").json()[-1]
    order = client.get(f"/api/orders/{placed['lucia']}").json()

    assert (summary["buyer"], summary["shop"], summary["total"]) == ("Lucía", "Autoservicio Las Lomas", 102_000)
    assert order["total"] == 102_000
    assert [(line["code"], line["quantity"], line["unit"]) for line in order["lines"]] == [("LIM-001", 1, "box")]


@pytest.mark.parametrize("path", ["/api/orders", "/api/orders/1"])
def test_orders_need_a_login(client: TestClient, path: str) -> None:
    assert client.get(path).status_code == 401


@pytest.mark.parametrize("number", ["999999", "0", "-1", "abc", str(2**70)])
def test_an_order_that_does_not_exist_is_not_a_server_error(client: TestClient, number: str) -> None:
    log_in(client, "admin")

    assert client.get(f"/api/orders/{number}").status_code in (404, 422)
