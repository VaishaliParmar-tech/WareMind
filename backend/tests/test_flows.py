"""Connected flows: editing master data, purchasing, sales, counting."""
from concurrent.futures import ThreadPoolExecutor

from conftest import Api
from test_app import act, ledger_mismatches, on_hand


def patch(api, path, body):
    return api.client.patch(path, json=body, headers=api.headers)


def warehouse_of(api):
    return api.get("/api/lookups").json()["warehouses"][0]["id"]


def stock_row(api, location):
    return next(r for r in api.get("/api/stock").json()["items"] if r["location_id"] == location)


def test_rename_shows_everywhere(org):
    act(org, "receive", "5")
    assert patch(org, f"/api/warehouses/{warehouse_of(org)}", {"name": "Surat"}).status_code == 200
    assert patch(org, f"/api/locations/{org.a}", {"name": "Dock"}).status_code == 200
    assert patch(org, f"/api/products/{org.product}", {"name": "Basmati"}).status_code == 200
    row = stock_row(org, org.a)
    assert (row["warehouse"], row["location"], row["product"]) == ("Surat", "Dock", "Basmati")
    assert org.get("/api/movements").json()["items"][0]["location"] == "Dock"
    assert any(a["action"] == "location.update" and a["old_values"] == {"name": "Receiving"}
               for a in org.get("/api/activity").json()["items"])


def test_cannot_deactivate_what_is_in_use(org):
    wh = warehouse_of(org)
    act(org, "receive", "5")
    for path in (f"/api/warehouses/{wh}", f"/api/locations/{org.a}", f"/api/products/{org.product}"):
        assert patch(org, path, {"is_active": False}).status_code == 409, path
    org.post("/api/transfers", {"from_location_id": org.a, "to_location_id": org.b,
                                "items": [{"product_id": org.product, "quantity": "5"}]})
    assert patch(org, f"/api/locations/{org.b}", {"is_active": False}).status_code == 409  # goods on the way
    transfer = org.get("/api/transfers").json()["items"][0]["id"]
    org.post(f"/api/transfers/{transfer}/receive")
    assert patch(org, f"/api/locations/{org.a}", {"is_active": False}).status_code == 200  # now empty
    assert act(org, "receive", "1").status_code == 404
    # The old receipt cannot be reversed into the closed location.
    first = org.get("/api/movements").json()["items"][-1]["transaction_id"]
    assert org.post(f"/api/transactions/{first}/reverse", {"reason": "x"}).status_code == 404
    assert act(org, "dispatch", "5", org.b).status_code == 201
    assert patch(org, f"/api/warehouses/{wh}", {"is_active": False}).status_code == 200
    assert act(org, "receive", "1", org.b).status_code == 404
    assert patch(org, f"/api/products/{org.product}", {"unit_id": org.unit + 1}).status_code == 409


def make_purchase(org, qty="100"):
    supplier = org.post("/api/suppliers", {"name": "Agro"}).json()["id"]
    order = org.post("/api/purchases", {"supplier_id": supplier, "warehouse_id": warehouse_of(org),
                                        "items": [{"product_id": org.product, "quantity": qty}]}).json()["id"]
    return order


def receive(org, order, qty, key=None):
    return org.post(f"/api/purchases/{order}/receive",
                    {"location_id": org.a, "items": [{"product_id": org.product, "quantity": qty}]}, key)


def purchase(org):
    return org.get("/api/purchases").json()["items"][0]


def test_purchase_flow_and_reversal(org):
    order = make_purchase(org)
    assert receive(org, order, "10").status_code == 409  # not approved yet
    org.post(f"/api/purchases/{order}/approve")
    tx = receive(org, order, "40", "po-key-0001")
    assert receive(org, order, "40", "po-key-0001").json()["id"] == tx.json()["id"]
    assert purchase(org)["status"] == "partially_received"
    assert patch(org, f"/api/products/{org.product}", {"is_active": False}).status_code == 409
    assert receive(org, order, "61").status_code == 409
    assert receive(org, order, "60").status_code == 201
    assert purchase(org)["status"] == "received" and on_hand(org) == {org.a: 100}
    assert org.post(f"/api/transactions/{tx.json()['id']}/reverse", {"reason": "wrong"}).status_code == 201
    assert purchase(org)["status"] == "partially_received" and float(purchase(org)["lines"][0]["done"]) == 60
    assert on_hand(org) == {org.a: 60} and not ledger_mismatches()


def make_sale(org, qty):
    return org.post("/api/sales", {"customer_name": "Mira", "items": [{"product_id": org.product, "quantity": qty}]}).json()["id"]


def test_sales_reserve_dispatch_cancel(org):
    act(org, "receive", "30")
    act(org, "receive", "20", org.b)
    order = make_sale(org, "40")
    assert org.post(f"/api/sales/{order}/dispatch").status_code == 409
    assert org.post(f"/api/sales/{order}/reserve").status_code == 200
    assert org.post(f"/api/sales/{order}/reserve").status_code == 200  # no double reservation
    assert sum(float(r["reserved"]) for r in org.get("/api/stock").json()["items"]) == 40
    assert act(org, "dispatch", "15").status_code == 409  # reserved stock is protected
    second = make_sale(org, "11")
    assert org.post(f"/api/sales/{second}/reserve").status_code == 409
    assert org.post(f"/api/sales/{order}/cancel").status_code == 200
    assert org.post(f"/api/sales/{second}/reserve").status_code == 200
    sent = org.post(f"/api/sales/{second}/dispatch", key="dispatch-key-1")
    assert sent.status_code == 201
    assert org.post(f"/api/sales/{second}/dispatch", key="dispatch-key-1").json()["id"] == sent.json()["id"]
    assert sum(on_hand(org).values()) == 39
    assert org.post(f"/api/sales/{second}/cancel").status_code == 409
    assert org.post(f"/api/transactions/{sent.json()['id']}/reverse", {"reason": "came back"}).status_code == 201
    assert org.post(f"/api/sales/{second}/reserve").status_code == 200
    assert org.post(f"/api/sales/{second}/dispatch").status_code == 201
    assert sum(on_hand(org).values()) == 39 and not ledger_mismatches()


def test_two_orders_cannot_reserve_the_same_stock(org):
    act(org, "receive", "10")
    orders_ = [make_sale(org, "7"), make_sale(org, "7")]
    with ThreadPoolExecutor(2) as pool:
        codes = sorted(pool.map(lambda o: org.post(f"/api/sales/{o}/reserve").status_code, orders_))
    assert codes == [200, 409]


def test_count_keeps_later_movements_and_is_blind(client, org):
    act(org, "receive", "50")
    email = "c_" + org.email
    org.post("/api/users", {"full_name": "M", "email": email, "password": "password123", "role": "Manager"})
    manager = Api(client, client.post("/api/auth/login", json={"email": email, "password": "password123"}).json()["token"])
    count = manager.post("/api/counts", {"location_id": org.a}).json()["id"]
    assert manager.post("/api/counts", {"location_id": org.a}).status_code == 409
    assert "system_qty" not in manager.get(f"/api/counts/{count}").json()["items"][0]
    assert patch(org, f"/api/locations/{org.a}", {"is_active": False}).status_code == 409
    assert manager.post(f"/api/counts/{count}/submit", {"items": [{"product_id": org.product, "counted_qty": "47"}]}).status_code == 200
    assert manager.post(f"/api/counts/{count}/approve").status_code == 403  # own count
    act(org, "receive", "10")  # arrives after counting
    assert org.post(f"/api/counts/{count}/approve").status_code == 200
    assert org.post(f"/api/counts/{count}/approve").status_code == 200
    assert on_hand(org) == {org.a: 57} and not ledger_mismatches()
    actions = [a["action"] for a in org.get("/api/activity").json()["items"]]
    assert actions.count("count.approve") == 1


def test_new_screens_respect_tenants(client, org):
    from conftest import make_org
    other = make_org(client)
    order = make_purchase(org)
    assert other.get("/api/purchases").json()["total"] == 0
    assert other.post(f"/api/purchases/{order}/approve").status_code == 404
    assert patch(other, f"/api/locations/{org.a}", {"name": "hacked"}).status_code == 404
