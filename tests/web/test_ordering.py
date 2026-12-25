from typing import Any

import psycopg
import pytest
from fastapi.testclient import TestClient

PASSWORD = "una clave de señora"


def log_in(client: TestClient, username: str) -> TestClient:
    assert client.post("/api/login", json={"username": username, "password": PASSWORD}).status_code == 200
    return client


@pytest.fixture
def lucia(client: TestClient) -> TestClient:
    return log_in(client, "lucia")


def put(client: TestClient, code: str, quantity: int, unit: str = "box") -> dict[str, Any]:
    answer = client.put(f"/api/draft/lines/{code}", json={"quantity": quantity, "unit": unit})
    assert answer.status_code == 200
    draft: dict[str, Any] = answer.json()
    return draft


def confirm(client: TestClient, version: int) -> dict[str, Any]:
    answer = client.post("/api/draft/confirm", json={"version": version})
    assert answer.status_code == 200
    result: dict[str, Any] = answer.json()
    return result


def stock(client: TestClient, code: str) -> int:
    units: int = next(p["stock_units"] for p in client.get("/api/products").json() if p["code"] == code)
    return units


@pytest.mark.parametrize(
    ("method", "path", "body"),
    [
        ("GET", "/api/products", None),
        ("GET", "/api/draft", None),
        ("PUT", "/api/draft/lines/LIM-001", {"quantity": 1, "unit": "box"}),
        ("DELETE", "/api/draft/lines/LIM-001", None),
        ("PUT", "/api/draft/delivery", {"date": "2026-12-29"}),
        ("POST", "/api/draft/confirm", {"version": 0}),
    ],
)
def test_everything_needs_a_login(client: TestClient, method: str, path: str, body: object) -> None:
    assert client.request(method, path, json=body).status_code == 401


def test_the_catalog_has_the_price_and_stock_of_a_box(lucia: TestClient) -> None:
    products = lucia.get("/api/products").json()

    assert len(products) == 9
    assert {
        "code": "LIM-002",
        "name": "Lavandina Brisol 5 L",
        "unit_price": 32_000,
        "units_per_box": 4,
        "box_price": 128_000,
        "stock_units": 40,
        "stock_boxes": 10,
    } in products


def test_searches_the_catalog(lucia: TestClient) -> None:
    found = lucia.get("/api/products", params={"search": "lavandinas 5 litros"}).json()

    assert [product["code"] for product in found] == ["LIM-002"]


def test_builds_a_draft_in_boxes_and_units(lucia: TestClient) -> None:
    put(lucia, "LIM-002", 2)
    draft = put(lucia, "LIM-003", 10, "unit")

    lines = [(line["quantity"], line["unit"], line["price"], line["total"]) for line in draft["lines"]]
    assert lines == [(2, "box", 128_000, 256_000), (10, "unit", 14_000, 140_000)]
    assert draft["total"] == 396_000
    assert draft["delivery_date"] == draft["delivery_options"][0]
    assert lucia.get("/api/draft").json() == draft


def test_removes_a_line(lucia: TestClient) -> None:
    put(lucia, "LIM-002", 2)

    assert lucia.delete("/api/draft/lines/LIM-002").json()["lines"] == []


def test_changes_the_delivery_date(lucia: TestClient) -> None:
    wanted = put(lucia, "LIM-002", 2)["delivery_options"][1]

    assert lucia.put("/api/draft/delivery", json={"date": wanted}).json()["delivery_date"] == wanted
    assert lucia.put("/api/draft/delivery", json={"date": "2099-01-01"}).status_code == 422


def test_says_how_much_there_is_when_it_is_not_enough(lucia: TestClient) -> None:
    answer = lucia.put("/api/draft/lines/LIM-002", json={"quantity": 11, "unit": "box"})

    assert (answer.status_code, answer.json()["detail"]) == (409, {"available": 40})


@pytest.mark.parametrize(
    ("code", "body", "status"),
    [
        ("LIM-002", {"quantity": 0, "unit": "box"}, 422),
        ("LIM-002", {"quantity": -1, "unit": "box"}, 422),
        ("LIM-002", {"quantity": 1.5, "unit": "box"}, 422),
        ("LIM-002", {"quantity": 1, "unit": "pallet"}, 422),
        ("LIM-002", {"quantity": 10**30, "unit": "box"}, 409),
        ("XXX-999", {"quantity": 1, "unit": "box"}, 404),
        ("%00", {"quantity": 1, "unit": "box"}, 422),
    ],
)
def test_rejects_a_bad_line(lucia: TestClient, code: str, body: object, status: int) -> None:
    assert lucia.put(f"/api/draft/lines/{code}", json=body).status_code == status
    assert lucia.get("/api/draft").json()["lines"] == []


def test_confirming_twice_creates_one_order(lucia: TestClient) -> None:
    draft = put(lucia, "LIM-002", 2)

    first = confirm(lucia, draft["version"])
    second = confirm(lucia, draft["version"])

    assert first["order"]["total"] == 256_000
    assert first["order"]["delivery_date"] == draft["delivery_date"]
    assert first["draft"]["lines"] == []
    assert second["order"] == first["order"]
    assert stock(lucia, "LIM-002") == 32


def test_does_not_confirm_a_draft_that_changed_in_another_tab(lucia: TestClient) -> None:
    seen = put(lucia, "LIM-002", 2)
    put(lucia, "LIM-002", 3)

    result = confirm(lucia, seen["version"])

    assert (result["order"], result["reason"]) == (None, "draft_changed")
    assert result["draft"]["lines"][0]["quantity"] == 3
    assert stock(lucia, "LIM-002") == 40


def test_shows_the_new_price_before_confirming(lucia: TestClient, test_database: str) -> None:
    seen = put(lucia, "LIM-002", 2)
    with psycopg.connect(test_database) as conn:
        conn.execute("UPDATE products SET unit_price = 33000 WHERE code = 'LIM-002'")

    result = confirm(lucia, seen["version"])

    assert (result["order"], result["reason"]) == (None, "price_changed")
    assert result["draft"]["total"] == 264_000
    # The new version was saved, so confirming what is now on the screen works.
    assert confirm(lucia, result["draft"]["version"])["order"]["total"] == 264_000


def test_says_what_is_missing_when_the_stock_is_gone(lucia: TestClient, test_database: str) -> None:
    seen = put(lucia, "LIM-002", 2)
    with psycopg.connect(test_database) as conn:
        conn.execute("UPDATE products SET stock_units = 5 WHERE code = 'LIM-002'")

    result = confirm(lucia, seen["version"])

    assert result["reason"] == "not_enough_stock"
    assert result["shortages"] == [{"code": "LIM-002", "requested": 8, "available": 5}]


def test_each_user_has_their_own_draft(lucia: TestClient) -> None:
    put(lucia, "LIM-002", 2)

    sofia = log_in(lucia, "sofia")

    assert sofia.get("/api/draft").json()["lines"] == []


def test_the_admin_cannot_order(client: TestClient) -> None:
    admin = log_in(client, "admin")

    assert admin.put("/api/draft/lines/LIM-002", json={"quantity": 1, "unit": "box"}).status_code == 403
    assert admin.post("/api/draft/confirm", json={"version": 0}).status_code == 403


def test_a_busy_product_can_be_tried_again(lucia: TestClient, test_database: str) -> None:
    draft = put(lucia, "LIM-002", 2)
    with psycopg.connect(test_database) as other:
        other.execute("SELECT 1 FROM products WHERE code = 'LIM-002' FOR UPDATE")
        assert lucia.post("/api/draft/confirm", json={"version": draft["version"]}).status_code == 503

    assert confirm(lucia, draft["version"])["order"] is not None
