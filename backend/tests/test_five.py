"""Barcode search, over-capacity warning, CSV import, order prices and the recovery code."""
import uuid

from conftest import Api
from test_app import act, ledger_mismatches, on_hand


def new_admin(client):
    email = f"{uuid.uuid4().hex[:8]}@example.com"
    r = client.post("/api/auth/register", json={"organization_name": "R Co", "full_name": "Ria", "email": email,
                                                "password": "first-pass-1"})
    return email, Api(client, r.json()["token"])


def test_barcode_is_searchable(org):
    code = "8901234567890"
    org.post("/api/products", {"sku": "bar-1", "name": "Scanned", "unit_id": org.unit, "barcode": code})
    assert [p["name"] for p in org.get(f"/api/products?search={code}").json()["items"]] == ["Scanned"]
    assert code in [p["barcode"] for p in org.get("/api/lookups").json()["products"]]


def test_overfull_location_is_reported(org):
    warehouse = org.post("/api/warehouses", {"code": "full", "name": "Small", "capacity": "5"}).json()["id"]
    location = next(l["id"] for l in org.get("/api/lookups").json()["locations"] if l["warehouse_id"] == warehouse)
    org.post("/api/stock/actions/receive", {"location_id": location, "items": [{"product_id": org.product, "quantity": "5"}]}, "a" * 16)
    labels = lambda: {n["label"]: n["count"] for n in org.get("/api/notifications").json()}
    assert "Locations over capacity" not in labels()
    count = org.post("/api/counts", {"location_id": location}).json()["id"]
    org.post(f"/api/counts/{count}/submit", {"items": [{"product_id": org.product, "counted_qty": "8"}]})
    assert org.post(f"/api/counts/{count}/approve", {}, "b" * 16).status_code == 200
    assert labels()["Locations over capacity"] == 1


def test_import_saves_all_rows(org):
    text = ("\ufeffSKU,Name,Unit,Category,Barcode,Reorder point,Unit cost,Space per unit\n"
            "imp-1,\"Nut, M8\",pcs,Hardware,111,5,2.50,\n"
            "imp-2,Rice,Kilogram,,,,,2\n\n")
    r = org.post("/api/products/import", {"csv": text})
    assert r.status_code == 201 and r.json() == {"added": 2}, r.text
    found = {p["sku"]: p for p in org.get("/api/products?search=IMP-").json()["items"]}
    assert found["IMP-1"]["name"] == "Nut, M8" and found["IMP-1"]["category"] == "Hardware"
    assert float(found["IMP-2"]["space_per_unit"]) == 2


def test_import_with_a_bad_row_saves_nothing(org):
    text = "sku,name,unit,barcode\nok-1,Good,pcs,\nok-1,Again,pcs,\nbad,Bad,nope,\nsci,Sci,pcs,8.9E+12\n,NoSku,pcs,\n"
    r = org.post("/api/products/import", {"csv": text})
    assert r.status_code == 422
    for part in ("Nothing was imported", "Line 3", "Line 4", "Line 5", "Line 6"):
        assert part in r.text
    assert org.get("/api/products?search=ok-1").json()["total"] == 0
    assert org.post("/api/products/import", {"csv": "name\nx\n"}).status_code == 422


def test_order_prices_totals_and_reports(org):
    supplier = org.post("/api/suppliers", {"name": "S"}).json()["id"]
    warehouse = org.get("/api/lookups").json()["warehouses"][0]["id"]
    line = {"product_id": org.product, "quantity": "4", "unit_price": "12.50"}
    po = org.post("/api/purchases", {"supplier_id": supplier, "warehouse_id": warehouse, "items": [line]}).json()["id"]
    assert float(org.get("/api/purchases").json()["items"][0]["lines"][0]["unit_price"]) == 12.5
    org.post(f"/api/purchases/{po}/approve", {})
    cards = lambda page: {c["label"]: c["value"] for c in org.get(f"/api/highlights/{page}").json()}
    assert cards("purchases")["Value still to arrive"] == 50

    act(org, "receive", "10")
    so = org.post("/api/sales", {"customer_name": "C", "items": [{**line, "unit_price": "20"}]}).json()["id"]
    org.post(f"/api/sales/{so}/reserve", {})
    assert cards("sales")["Value of goods sent"] == 0
    assert org.post(f"/api/sales/{so}/dispatch", None, "c" * 16).status_code == 201
    assert cards("sales")["Value of goods sent"] == 80
    report = org.get("/api/reports/sales").text
    assert "unit_price" in report and "80.00" in report
    assert org.post("/api/sales", {"customer_name": "C", "items": [{**line, "unit_price": "-1"}]}).status_code == 422
    assert not ledger_mismatches()


def test_recovery_code_resets_a_forgotten_password(client):
    email, api = new_admin(client)
    assert api.get("/api/auth/me").json()["has_recovery_code"] is False
    assert api.post("/api/auth/recovery-code", {"current_password": "wrong-pass"}).status_code == 400
    code = api.post("/api/auth/recovery-code", {"current_password": "first-pass-1"}).json()["code"]
    assert api.get("/api/auth/me").json()["has_recovery_code"] is True
    reset = lambda c, who=email: client.post("/api/auth/reset-password",
                                             json={"email": who, "code": c, "new_password": "second-pass-2"})
    assert reset("0000-0000-0000-0000").status_code == 400
    assert reset(code, "nobody@example.com").status_code == 400
    r = reset(code.lower().replace("-", " "))  # typed loosely
    assert r.status_code == 200 and r.json()["user"]["email"] == email
    assert api.get("/api/auth/me").status_code == 401  # the old session is signed out
    assert client.post("/api/auth/login", json={"email": email, "password": "second-pass-2"}).status_code == 200
    assert reset(code).status_code == 400  # one use only


def test_guessing_codes_is_slowed(client):
    email, _ = new_admin(client)
    body = {"email": email, "code": "x", "new_password": "second-pass-2"}
    codes = [client.post("/api/auth/reset-password", json=body).status_code for _ in range(7)]
    assert codes[-1] == 429
    assert client.post("/api/auth/login", json={"email": email, "password": "first-pass-1"}).status_code == 200
