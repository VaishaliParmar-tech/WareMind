"""Partial dispatch and receipt, rejected goods, editing drafts."""
from test_app import act, ledger_mismatches, on_hand
from test_flows import make_purchase, warehouse_of
from test_manage import patch  # noqa: F401  (shared helper)


def put(org, path, body):
    return org.client.put(path, json=body, headers=org.headers)


def sale(org, qty="10"):
    order = org.post("/api/sales", {"customer_name": "Mira", "items": [{"product_id": org.product, "quantity": qty}]}).json()["id"]
    return order


def row(org, path):
    return org.get(path).json()["items"][0]


def line(org, qty):
    return {"items": [{"product_id": org.product, "quantity": qty}]}


def test_partial_dispatch_then_rest(org):
    act(org, "receive", "20")
    order = sale(org)
    org.post(f"/api/sales/{order}/reserve")
    assert org.post(f"/api/sales/{order}/dispatch", line(org, "11"), key="too-much-01").status_code == 409
    assert org.post(f"/api/sales/{order}/dispatch", line(org, "4"), key="part-one-01").status_code == 201
    assert org.post(f"/api/sales/{order}/dispatch", line(org, "4"), key="part-one-01").status_code == 201  # retry
    got = row(org, "/api/sales")
    assert got["status"] == "partially_dispatched"
    assert (float(got["lines"][0]["done"]), float(got["lines"][0]["reserved"])) == (4, 6)
    assert on_hand(org) == {org.a: 16}
    assert org.post(f"/api/sales/{order}/dispatch", key="rest-of-it1").status_code == 201
    assert row(org, "/api/sales")["status"] == "dispatched" and on_hand(org) == {org.a: 10}
    assert not ledger_mismatches()


def test_cancel_rest_of_partly_sent_order(org):
    act(org, "receive", "20")
    order = sale(org)
    org.post(f"/api/sales/{order}/reserve")
    org.post(f"/api/sales/{order}/dispatch", line(org, "4"), key="part-one-02")
    assert org.post(f"/api/sales/{order}/cancel").status_code == 200
    stock = org.get("/api/stock").json()["items"][0]
    assert (float(stock["on_hand"]), float(stock["reserved"])) == (16, 0)


def transfer_of(org, qty="6"):
    act(org, "receive", "10")
    org.post("/api/transfers", {"from_location_id": org.a, "to_location_id": org.b,
                                "items": [{"product_id": org.product, "quantity": qty}]})
    return row(org, "/api/transfers")["id"]


def test_partial_receipt_with_loss(org):
    t = transfer_of(org)
    url = f"/api/transfers/{t}/receive"
    part = lambda r, l: {"items": [{"product_id": org.product, "received": r, "lost": l}]}
    assert org.post(url, part("7", "0"), key="recv-too-much").status_code == 409
    assert org.post(url, part("2", "1"), key="recv-part-001").status_code == 200
    assert row(org, "/api/transfers")["status"] == "in_transit"
    assert org.post(url, part("0", "3"), key="recv-part-002").status_code == 200
    got = row(org, "/api/transfers")
    assert got["status"] == "received" and float(got["lines"][0]["lost"]) == 4
    assert on_hand(org) == {org.a: 4, org.b: 2} and not ledger_mismatches()


def test_cancel_after_partial_receipt_returns_only_the_rest(org):
    t = transfer_of(org)
    org.post(f"/api/transfers/{t}/receive", {"items": [{"product_id": org.product, "received": "2", "lost": "1"}]},
             key="recv-part-003")
    assert org.post(f"/api/transfers/{t}/cancel", key="cancel-rest-1").status_code == 200
    assert on_hand(org) == {org.a: 7, org.b: 2}


def test_rejected_goods_stay_outstanding(org):
    order = make_purchase(org)
    org.post(f"/api/purchases/{order}/approve")
    url = f"/api/purchases/{order}/receive"
    body = {"location_id": org.a, "items": [{"product_id": org.product, "rejected": "3", "reject_reason": "Torn bags"}]}
    assert org.post(url, body, key="all-rejected1").status_code == 201
    assert org.post(url, body, key="all-rejected1").status_code == 201
    got = row(org, "/api/purchases")
    assert got["status"] == "approved" and float(got["lines"][0]["rejected"]) == 3
    assert on_hand(org) == {}


def test_edit_draft_orders_only(org):
    order = make_purchase(org)
    current = row(org, "/api/purchases")
    body = {"supplier_id": current["supplier_id"], "warehouse_id": warehouse_of(org), "items": line(org, "7")["items"]}
    assert put(org, f"/api/purchases/{order}", body).status_code == 200
    assert float(row(org, "/api/purchases")["lines"][0]["ordered"]) == 7
    org.post(f"/api/purchases/{order}/approve")
    assert put(org, f"/api/purchases/{order}", body).status_code == 409
    s = sale(org, "2")
    assert put(org, f"/api/sales/{s}", {"customer_name": "Asha", **line(org, "5")}).status_code == 200
    got = row(org, "/api/sales")
    assert got["customer_name"] == "Asha" and float(got["lines"][0]["ordered"]) == 5
