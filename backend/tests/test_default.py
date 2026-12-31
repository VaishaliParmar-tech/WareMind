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
