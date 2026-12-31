"""Numbers and names about warehouses and locations must agree on every screen."""
from test_app import act
from test_capacity import patch
from test_extras import ask


def cards(org, page):
    return {c["label"]: c["value"] for c in org.get(f"/api/highlights/{page}").json()}


def test_low_stock_is_counted_the_same_everywhere(org):
    # Rice has a reorder point of 50 and no stock yet.
    assert org.get("/api/dashboard").json()["low_stock_count"] == cards(org, "stock")["Low stock"] == 1
    found = org.get("/api/stock/summary?status=low_stock").json()["items"]
    assert [r["status"] for r in found] == ["out_of_stock"]
    act(org, "receive", "100")
    assert org.get("/api/dashboard").json()["low_stock_count"] == cards(org, "stock")["Low stock"] == 0


def test_locations_of_an_inactive_warehouse_are_not_counted(org):
    before = org.get("/api/dashboard").json()["locations"]
    w = org.post("/api/warehouses", {"code": "old", "name": "Old", "capacity": "10"}).json()["id"]
    assert org.get("/api/dashboard").json()["locations"] == before + 1
    assert patch(org, f"/api/warehouses/{w}", {"is_active": False}).status_code == 200
    assert org.get("/api/dashboard").json()["locations"] == before
    assert cards(org, "warehouses")["Locations"] == before


def test_lists_say_which_warehouse(org):
    act(org, "receive", "10")
    org.post("/api/transfers", {"from_location_id": org.a, "to_location_id": org.b,
                                "items": [{"product_id": org.product, "quantity": "1"}]})
    org.post("/api/counts", {"location_id": org.a})
    assert org.get("/api/movements").json()["items"][0]["warehouse"] == "Ahmedabad"
    assert org.get("/api/dashboard").json()["recent"][0]["warehouse"] == "Ahmedabad"
    transfer = org.get("/api/transfers").json()["items"][0]
    assert transfer["source_warehouse"] == transfer["destination_warehouse"] == "Ahmedabad"
    assert org.get("/api/counts").json()["items"][0]["warehouse"] == "Ahmedabad"


def test_location_with_a_waiting_write_off_stays_on(org):
    act(org, "receive", "5")
    ask(org)
    act(org, "dispatch", "5")
    refused = patch(org, f"/api/locations/{org.a}", {"is_active": False})
    assert refused.status_code == 409 and "write-off" in refused.text


def test_warehouse_summary_counts_each_product_once(org):
    w = next(w for w in org.get("/api/lookups").json()["warehouses"] if w["name"] == "Ahmedabad")
    assert w["address"] is None
    assert patch(org, f"/api/products/{org.product}", {"unit_cost": "2.50"}).status_code == 200
    act(org, "receive", "10", location=org.a)
    act(org, "receive", "4", location=org.b)
    assert org.get("/api/warehouses/summary").json() == [{"warehouse_id": w["id"], "products": 1, "value": 35}]


def test_name_address_and_capacity_save_together(org):
    w = org.post("/api/warehouses", {"code": "sur", "name": "Surat", "capacity": "100"}).json()["id"]
    org.post("/api/locations", {"warehouse_id": w, "code": "r", "name": "Receiving", "capacity": "60"})
    refused = patch(org, f"/api/warehouses/{w}", {"name": "Surat North", "address": "Ring Road", "capacity": "50"})
    assert refused.status_code == 409
    saved = next(x for x in org.get("/api/lookups").json()["warehouses"] if x["id"] == w)
    assert saved["name"] == "Surat" and saved["address"] is None
    assert patch(org, f"/api/warehouses/{w}", {"name": "Surat North", "address": "Ring Road", "capacity": "80"}).status_code == 200
    saved = next(x for x in org.get("/api/lookups").json()["warehouses"] if x["id"] == w)
    assert (saved["name"], saved["address"], float(saved["capacity"])) == ("Surat North", "Ring Road", 80)


def test_warehouse_and_location_filters(org):
    w = org.post("/api/warehouses", {"code": "sur", "name": "Surat", "capacity": "100"}).json()["id"]
    there = org.post("/api/locations", {"warehouse_id": w, "code": "r", "name": "Receiving", "capacity": "60"}).json()["id"]
    act(org, "receive", "10", location=org.a)
    act(org, "receive", "15", location=there)

    def get(path):
        return org.get(path).json()

    assert [m["quantity"] for m in get(f"/api/movements?location_id={there}")["items"]] == [15]
    for query in (f"warehouse_id={w}", f"location_id={there}"):
        seen = get(f"/api/dashboard?{query}")
        assert seen["products"] == 1 and [m["location"] for m in seen["recent"]] == ["Receiving"]
        assert sum(day["in"] for day in seen["week"]) == 1
    assert [(s["name"], float(s["used"])) for s in get(f"/api/dashboard?location_id={there}")["space"]] == [("Receiving", 15)]
    whole = {s["name"]: (float(s["capacity"]), float(s["used"])) for s in get("/api/dashboard")["space"]}
    assert whole["Surat"] == (100, 15)
    for name in ("stock", "stock-summary", "movements"):
        text = org.get(f"/api/reports/{name}?location_id={there}").text
        assert "Rice" in text and "15" in text and "10.0000" not in text
