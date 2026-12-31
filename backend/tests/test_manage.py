"""Users, passwords, product and supplier editing, warehouse views, transfer cancel."""
from conftest import Api
from test_app import act, ledger_mismatches, on_hand
from test_flows import make_purchase, patch, warehouse_of


def add_staff(client, org):
    email = "s_" + org.email
    user_id = org.post("/api/users", {"full_name": "Staff", "email": email, "password": "password123", "role": "Staff"}).json()["id"]
    return user_id, email


def login(client, email, password="password123"):
    return client.post("/api/auth/login", json={"email": email, "password": password})


def test_deactivate_and_reset_user(client, org):
    user_id, email = add_staff(client, org)
    staff = Api(client, login(client, email).json()["token"])
    assert patch(org, f"/api/users/{user_id}", {"password": "newpassword1"}).status_code == 200
    assert staff.get("/api/stock").status_code == 401  # old session ends
    staff = Api(client, login(client, email, "newpassword1").json()["token"])
    assert patch(org, f"/api/users/{user_id}", {"is_active": False}).status_code == 200
    assert staff.get("/api/stock").status_code == 401
    assert login(client, email, "newpassword1").status_code == 401
    me = org.get("/api/auth/me").json()["id"]
    assert patch(org, f"/api/users/{me}", {"is_active": False}).status_code == 409


def test_user_management_needs_permission_and_same_company(client, org):
    from test_app import make_org
    user_id, email = add_staff(client, org)
    staff = Api(client, login(client, email).json()["token"])
    assert patch(staff, f"/api/users/{user_id}", {"role": "Admin"}).status_code == 403
    assert patch(make_org(client), f"/api/users/{user_id}", {"is_active": False}).status_code == 404


def test_change_own_password(client, org):
    bad = org.post("/api/auth/password", {"current_password": "nope", "new_password": "another-pass"})
    assert bad.status_code == 400
    good = org.post("/api/auth/password", {"current_password": "password123", "new_password": "another-pass"})
    assert good.status_code == 200
    assert org.get("/api/stock").status_code == 401
    assert Api(client, good.json()["token"]).get("/api/stock").status_code == 200


def test_edit_product_and_supplier(org):
    url = f"/api/products/{org.product}"
    assert patch(org, url, {"category": "Grain", "barcode": "890", "unit_cost": "42.50", "reorder_point": 5}).status_code == 200
    row = org.get("/api/products").json()["items"][0]
    assert (row["category"], row["barcode"], float(row["unit_cost"])) == ("Grain", "890", 42.5)
    assert patch(org, url, {"category": "", "barcode": "", "unit_cost": None}).status_code == 200
    row = org.get("/api/products").json()["items"][0]
    assert (row["category"], row["barcode"], row["unit_cost"]) == (None, None, None)
    order = make_purchase(org)
    supplier = org.get("/api/suppliers").json()[0]["id"]
    assert patch(org, f"/api/suppliers/{supplier}", {"phone": "999"}).status_code == 200
    assert patch(org, f"/api/suppliers/{supplier}", {"is_active": False}).status_code == 409
    org.post(f"/api/purchases/{order}/cancel")
    assert patch(org, f"/api/suppliers/{supplier}", {"is_active": False}).status_code == 200


def test_cancel_transfer_returns_stock(org):
    act(org, "receive", "10")
    org.post("/api/transfers", {"from_location_id": org.a, "to_location_id": org.b,
                                "items": [{"product_id": org.product, "quantity": "4"}]})
    transfer = org.get("/api/transfers").json()["items"][0]["id"]
    assert org.post(f"/api/transfers/{transfer}/cancel", key="cancel-key-1").status_code == 200
    assert org.post(f"/api/transfers/{transfer}/cancel", key="cancel-key-1").status_code == 200  # retry
    assert org.post(f"/api/transfers/{transfer}/receive").status_code == 409
    assert on_hand(org) == {org.a: 10}
    assert not ledger_mismatches()


def test_warehouse_contents(org):
    act(org, "receive", "10")
    assert org.get("/api/locations/summary").json() == [{"location_id": org.a, "products": 1, "used": float(10)}]
    assert org.get("/api/stock", params={"warehouse_id": warehouse_of(org)}).json()["total"] == 1
    act(org, "dispatch", "10")
    assert org.get("/api/stock").json()["total"] == 0  # empty rows are hidden


def test_list_filters(org):
    act(org, "receive", "10")
    act(org, "dispatch", "2")
    total = lambda path, **p: org.get(path, params=p).json()["total"]
    assert total("/api/movements", movement_type="dispatch") == 1
    assert total("/api/movements", search="ric", warehouse_id=warehouse_of(org)) == 2
    assert total("/api/movements", start="2999-01-01T00:00:00Z") == 0
    patch(org, f"/api/products/{org.product}", {"category": "Grain"})
    category = org.get("/api/lookups").json()["categories"][0]["id"]
    assert total("/api/stock", category_id=category) == 1
    assert total("/api/products", active=False) == 0
    make_purchase(org)
    assert total("/api/purchases", status="draft", search="agr") == 1
    assert total("/api/purchases", status="approved") == 0
    org.post("/api/sales", {"customer_name": "Mira", "items": [{"product_id": org.product, "quantity": "1"}]})
    assert total("/api/sales", search="mir") == 1 and total("/api/sales", status="dispatched") == 0
    assert total("/api/transfers", status="received") == 0


def test_week_chart(org):
    act(org, "receive", "10")
    act(org, "dispatch", "1")
    week = org.get("/api/dashboard", params={"tz_offset": 330}).json()["week"]
    assert len(week) == 7 and (week[-1]["in"], week[-1]["out"]) == (1, 1) and week[0]["in"] == 0


def test_delete_only_unused(org):
    drop = lambda path: org.client.delete(path, headers=org.headers).status_code
    spare = org.post("/api/products", {"sku": "spare", "name": "Spare", "unit_id": org.unit}).json()["id"]
    supplier = org.post("/api/suppliers", {"name": "Temp"}).json()["id"]
    act(org, "receive", "1")
    assert drop(f"/api/products/{org.product}") == 409
    assert drop(f"/api/locations/{org.a}") == 409
    assert drop(f"/api/warehouses/{warehouse_of(org)}") == 409
    assert drop(f"/api/products/{spare}") == 200 and drop(f"/api/suppliers/{supplier}") == 200
    assert drop(f"/api/locations/{org.b}") == 200
    assert drop(f"/api/products/{spare}") == 404
    assert on_hand(org) == {org.a: 1}


def test_delete_needs_same_company(client, org):
    from test_app import make_org
    other = make_org(client)
    assert other.client.delete(f"/api/products/{org.product}", headers=other.headers).status_code == 404


def test_every_screen_has_highlights(org):
    for page in ["stock", "receipts", "deliveries", "adjustments", "movements", "products", "warehouses", "users", "activity",
                 "transfers", "purchases", "sales", "counts"]:
        r = org.get(f"/api/highlights/{page}")
        assert r.status_code == 200 and r.json(), page
    assert org.get("/api/highlights/nothing").status_code == 404
