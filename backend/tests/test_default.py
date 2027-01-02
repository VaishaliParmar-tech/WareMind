"""The built-in Default warehouse: one location, unlimited, locked."""


def default(org):
    data = org.get("/api/lookups").json()
    warehouse = next(w for w in data["warehouses"] if w["is_default"])
    locations = [l for l in data["locations"] if l["warehouse_id"] == warehouse["id"]]
    return warehouse, locations


def test_new_company_starts_with_an_unlimited_default(org):
    warehouse, locations = default(org)
    assert warehouse["capacity"] is None and len(locations) == 1 and locations[0]["capacity"] is None
    r = org.post("/api/stock/actions/receive", {"location_id": locations[0]["id"],
                                                "items": [{"product_id": org.product, "quantity": "999999"}]})
    assert r.status_code == 201


def test_default_cannot_be_changed(org):
    warehouse, [location] = default(org)
    send = lambda method, path, body=None: org.client.request(method, path, json=body, headers=org.headers).status_code
    for body in ({"name": "Mine"}, {"capacity": "10"}, {"is_active": False}):
        assert send("PATCH", f"/api/warehouses/{warehouse['id']}", body) == 409
    for body in ({"name": "Mine"}, {"capacity": "10"}, {"is_active": False}):
        assert send("PATCH", f"/api/locations/{location['id']}", body) == 409
    assert send("DELETE", f"/api/locations/{location['id']}") == 409
    assert send("DELETE", f"/api/warehouses/{warehouse['id']}") == 409
    assert org.post("/api/locations", {"warehouse_id": warehouse["id"], "code": "x", "name": "X"}).status_code == 409
    assert default(org) == (warehouse, [location])


def test_codes_are_made_when_left_out(org):
    first = org.post("/api/warehouses", {"name": "One", "capacity": "100"}).json()["id"]
    org.post("/api/warehouses", {"name": "Two", "capacity": "100"})
    org.post("/api/locations", {"warehouse_id": first, "name": "A", "capacity": "10"})
    org.post("/api/locations", {"warehouse_id": first, "name": "B", "capacity": "10"})
    data = org.get("/api/lookups").json()
    assert {w["code"] for w in data["warehouses"]} >= {"WH-1", "WH-2"}
    assert {x["code"] for x in data["locations"] if x["warehouse_id"] == first} == {"MAIN", "LOC-1", "LOC-2"}


def test_product_gets_a_sku_and_a_usual_place(org):
    unit = org.get("/api/lookups").json()["units"][0]["id"]
    wh = org.post("/api/warehouses", {"name": "One", "capacity": "100"}).json()["id"]
    place = org.post("/api/locations", {"warehouse_id": wh, "name": "A", "capacity": "10"}).json()["id"]
    first = org.post("/api/products", {"name": "Tea", "unit_id": unit, "location_id": place}).json()["id"]
    org.post("/api/products", {"name": "Salt", "unit_id": unit})
    found = org.get(f"/api/products/{first}").json()
    assert found["sku"] == "SKU-0001" and found["location_id"] == place
    assert org.client.delete(f"/api/locations/{place}", headers=org.headers).status_code == 200
    assert org.get(f"/api/products/{first}").json()["location_id"] is None
    assert org.post("/api/products", {"name": "Oil", "unit_id": unit, "location_id": 999999}).status_code == 404
    preview = org.get("/api/reports/stock-summary?preview=true").json()
    assert {row["sku"] for row in preview["rows"]} >= {"SKU-0001", "SKU-0002"}
