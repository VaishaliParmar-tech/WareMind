"""Warehouse capacity shared between the main location and the others."""
from concurrent.futures import ThreadPoolExecutor


def make(org, capacity="10"):
    return org.post("/api/warehouses", {"code": "cap", "name": "Surat", "capacity": capacity}).json()["id"]


def add(org, warehouse, code, capacity):
    return org.post("/api/locations", {"warehouse_id": warehouse, "code": code, "name": code, "capacity": capacity})


def sizes(org, warehouse):
    return {r["code"]: float(r["capacity"]) for r in org.get("/api/lookups").json()["locations"]
            if r["warehouse_id"] == warehouse}


def patch(org, path, body):
    return org.client.patch(path, json=body, headers=org.headers)


def test_new_locations_take_from_main_until_it_is_empty(org):
    w = make(org)
    assert sizes(org, w) == {"MAIN": 10}
    assert add(org, w, "a", "5").status_code == 201 and sizes(org, w) == {"MAIN": 5, "A": 5}
    assert add(org, w, "b", "6").status_code == 409
    assert add(org, w, "b", "5").status_code == 201 and sizes(org, w) == {"MAIN": 0, "A": 5, "B": 5}
    assert add(org, w, "c", "1").status_code == 409
    assert add(org, w, "c", None).status_code == 422


def test_resize_switch_off_and_delete_return_space(org):
    w = make(org)
    a = add(org, w, "a", "4").json()["id"]
    main = next(r["id"] for r in org.get("/api/lookups").json()["locations"] if r["warehouse_id"] == w and r["is_main"])
    assert patch(org, f"/api/locations/{a}", {"capacity": "7"}).status_code == 200 and sizes(org, w)["MAIN"] == 3
    assert patch(org, f"/api/warehouses/{w}", {"capacity": "6"}).status_code == 409
    assert patch(org, f"/api/warehouses/{w}", {"capacity": "20"}).status_code == 200 and sizes(org, w)["MAIN"] == 13
    assert patch(org, f"/api/locations/{a}", {"is_active": False}).status_code == 200 and sizes(org, w)["MAIN"] == 20
    assert patch(org, f"/api/locations/{a}", {"is_active": True}).status_code == 200 and sizes(org, w)["MAIN"] == 13
    assert patch(org, f"/api/locations/{main}", {"is_active": False}).status_code == 409
    assert org.client.delete(f"/api/locations/{main}", headers=org.headers).status_code == 409
    assert org.client.delete(f"/api/locations/{a}", headers=org.headers).status_code == 200
    assert sizes(org, w) == {"MAIN": 20}
    assert org.client.delete(f"/api/warehouses/{w}", headers=org.headers).status_code == 200


def test_capacity_can_be_added_to_an_old_warehouse(org):
    w = org.post("/api/warehouses", {"code": "old", "name": "Old"}).json()["id"]
    assert add(org, w, "shelf", None).status_code == 201
    assert patch(org, f"/api/warehouses/{w}", {"capacity": "8"}).status_code == 200
    assert sizes(org, w) == {"MAIN": 8, "SHELF": 0}


def receive(org, location, qty, product=None):
    return org.post("/api/stock/actions/receive",
                    {"location_id": location, "items": [{"product_id": product or org.product, "quantity": qty}]})


def ids(org, warehouse):
    return {r["code"]: r["id"] for r in org.get("/api/lookups").json()["locations"] if r["warehouse_id"] == warehouse}


def test_stock_must_fit_and_space_per_unit_counts(org):
    w = make(org)
    main = ids(org, w)["MAIN"]
    box = org.post("/api/products", {"sku": "box", "name": "Box", "unit_id": org.unit, "space_per_unit": "2.5"}).json()["id"]
    assert receive(org, main, "6").status_code == 201
    over = receive(org, main, "2", box)
    assert over.status_code == 409 and "4 free, 5 needed" in over.json()["detail"]
    assert receive(org, main, "1", box).status_code == 201
    assert receive(org, main, "1.5").status_code == 201 and receive(org, main, "0.1").status_code == 409
    used = {r["location_id"]: float(r["used"]) for r in org.get("/api/locations/summary").json()}
    assert used[main] == 10


def test_space_in_use_cannot_be_given_away(org):
    w = make(org)
    receive(org, ids(org, w)["MAIN"], "8")
    assert add(org, w, "a", "3").status_code == 409
    assert add(org, w, "a", "2").status_code == 201
    assert patch(org, f"/api/warehouses/{w}", {"capacity": "9"}).status_code == 409


def test_transfer_must_fit_but_can_always_go_back(org):
    w = make(org, "5")
    main = ids(org, w)["MAIN"]
    receive(org, org.a, "20")
    org.post("/api/transfers", {"from_location_id": org.a, "to_location_id": main,
                                "items": [{"product_id": org.product, "quantity": "8"}]})
    t = org.get("/api/transfers").json()["items"][0]["id"]
    assert org.post(f"/api/transfers/{t}/receive").status_code == 409
    part = {"items": [{"product_id": org.product, "received": "5"}]}
    assert org.post(f"/api/transfers/{t}/receive", part).status_code == 200
    assert org.post(f"/api/transfers/{t}/cancel").status_code == 200


def test_old_warehouse_keeps_its_stock_when_capacity_is_set(org):
    w = org.post("/api/warehouses", {"code": "old", "name": "Old"}).json()["id"]
    shelf = add(org, w, "shelf", None).json()["id"]
    receive(org, shelf, "6")
    assert patch(org, f"/api/warehouses/{w}", {"capacity": "5"}).status_code == 409
    assert patch(org, f"/api/warehouses/{w}", {"capacity": "10"}).status_code == 200
    assert sizes(org, w) == {"MAIN": 4, "SHELF": 6}


def test_deliveries_at_the_same_time_cannot_overfill(org):
    w = make(org, "10")
    main = ids(org, w)["MAIN"]
    with ThreadPoolExecutor(8) as pool:
        codes = list(pool.map(lambda _: receive(org, main, "3").status_code, range(8)))
    assert codes.count(201) == 3 and codes.count(409) == 5
