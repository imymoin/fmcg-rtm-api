from concurrent.futures import ThreadPoolExecutor

import pytest

from app.repositories.outlets import OutletRepository


def order(*items):
    return {"sales_rep_id": "rep_1", "outlet_id": "out_1",
            "items": [{"sku_code": sku, "qty": qty} for sku, qty in items]}


@pytest.fixture
def snapshot(query):
    def take():
        return (
            query("SELECT sku_code, stock_qty FROM products ORDER BY sku_code"),
            query("SELECT current_due FROM outlets WHERE id = 'out_1'"),
            query("SELECT count(*) FROM orders"),
            query("SELECT count(*) FROM order_items"),
        )
    return take


def test_successful_order_updates_stock_and_due(client, checked_in, query):
    response = client.post("/api/v1/orders",
                           json=order(("SKU-TEA-500G", 10), ("SKU-BISC-100G", 20)))

    assert response.status_code == 201
    assert response.json()["status"] == "CONFIRMED"
    assert response.json()["total_amount"] == 2900
    stock = dict(query("SELECT sku_code, stock_qty FROM products"))
    assert stock["SKU-TEA-500G"] == 190 and stock["SKU-BISC-100G"] == 980
    assert query("SELECT current_due FROM outlets WHERE id = 'out_1'")[0][0] == 4900
    assert query("SELECT count(*) FROM order_items")[0][0] == 2


@pytest.mark.parametrize("items, error", [
    ([("SKU-BISC-100G", 5), ("SKU-ATTA-5KG", 51)], "INSUFFICIENT_STOCK"),
    ([("SKU-ATTA-5KG", 30), ("SKU-ATTA-5KG", 30)], "INSUFFICIENT_STOCK"),
    ([("SKU-TEA-500G", 33)], "CREDIT_LIMIT_EXCEEDED"),
    ([("SKU-TEA-500G", 1), ("SKU-NOPE", 1)], "UNKNOWN_SKU"),
])
def test_rejected_order_changes_nothing(client, checked_in, snapshot, items, error):
    before = snapshot()

    response = client.post("/api/v1/orders", json=order(*items))

    assert response.status_code == 400
    assert response.json()["error"] == error
    assert snapshot() == before


def test_order_exactly_at_credit_limit_is_allowed(client, checked_in):
    # due 2000 + 32 x 250 = 10000
    assert client.post("/api/v1/orders", json=order(("SKU-TEA-500G", 32))).status_code == 201


def test_order_requires_check_in_today(client, checked_in, query):
    query("UPDATE visits SET checked_in_at = checked_in_at - interval '1 day' RETURNING id")

    response = client.post("/api/v1/orders", json=order(("SKU-TEA-500G", 1)))

    assert response.status_code == 400
    assert response.json()["error"] == "CHECK_IN_REQUIRED"


def test_failure_midway_rolls_back_the_transaction(client, checked_in, snapshot, monkeypatch):
    def boom(*_):
        raise RuntimeError("database fell over")
    monkeypatch.setattr(OutletRepository, "add_due", boom)  # the last write
    before = snapshot()

    with pytest.raises(RuntimeError):
        client.post("/api/v1/orders", json=order(("SKU-TEA-500G", 1)))

    assert snapshot() == before


def test_concurrent_orders_cannot_exceed_credit_limit(client, checked_in, query):
    # Each order is 5000; only one fits in the remaining 8000.
    with ThreadPoolExecutor(max_workers=4) as pool:
        responses = list(pool.map(
            lambda _: client.post("/api/v1/orders", json=order(("SKU-TEA-500G", 20))),
            range(4)))

    assert sorted(r.status_code for r in responses) == [201, 400, 400, 400]
    assert query("SELECT current_due FROM outlets WHERE id = 'out_1'")[0][0] == 7000
    assert query("SELECT stock_qty FROM products WHERE sku_code = 'SKU-TEA-500G'")[0][0] == 180
