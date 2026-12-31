from concurrent.futures import ThreadPoolExecutor

import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from app.core.database import engine
from conftest import Api, make_org


def act(api, action, qty, location=None, key=None, **extra):
    return api.post(f"/api/stock/actions/{action}",
                    {"location_id": location or api.a, "items": [{"product_id": api.product, "quantity": qty}], **extra}, key)


def on_hand(api):
    return {r["location_id"]: float(r["on_hand"]) for r in api.get("/api/stock").json()["items"]}


def ledger_mismatches():
    with engine.connect() as c:
        return c.execute(text("""
            SELECT 1 FROM stock_balances b LEFT JOIN stock_movements m USING (organization_id, product_id, location_id)
            GROUP BY b.organization_id, b.product_id, b.location_id, b.on_hand
            HAVING b.on_hand <> COALESCE(SUM(m.quantity), 0)""")).all()


def test_receive_transfer_dispatch(org):
    assert act(org, "receive", "100").status_code == 201
    assert org.post("/api/transfers", {"from_location_id": org.a, "to_location_id": org.b,
                                       "items": [{"product_id": org.product, "quantity": "60"}]}).status_code == 201
    assert on_hand(org) == {org.a: 40}
    transfer = org.get("/api/transfers").json()["items"][0]
    assert transfer["status"] == "in_transit" and transfer["lines"][0]["product"] == "Rice"
    assert org.post(f"/api/transfers/{transfer['id']}/receive").status_code == 200
    assert org.post(f"/api/transfers/{transfer['id']}/receive").status_code == 409  # cannot receive twice
    assert act(org, "dispatch", "25.5", org.b).status_code == 201
    assert on_hand(org) == {org.a: 40, org.b: 34.5}
    assert not ledger_mismatches()


def test_retry_does_not_post_twice(org):
    first = act(org, "receive", "10", key="retry-key-1")
    again = act(org, "receive", "10", key="retry-key-1")
    assert first.json()["id"] == again.json()["id"]
    assert on_hand(org) == {org.a: 10}
    assert act(org, "receive", "11", key="retry-key-1").status_code == 409


def test_identical_requests_at_the_same_time(org):
    with ThreadPoolExecutor(8) as pool:
        results = list(pool.map(lambda _: act(org, "receive", "5", key="same-key-123"), range(8)))
    assert {r.status_code for r in results} == {201}
    assert len({r.json()["id"] for r in results}) == 1
    assert on_hand(org) == {org.a: 5}


def test_concurrent_dispatch_never_goes_negative(org):
    act(org, "receive", "10")
    with ThreadPoolExecutor(10) as pool:
        codes = list(pool.map(lambda _: act(org, "dispatch", "3").status_code, range(10)))
    assert codes.count(201) == 3 and codes.count(409) == 7
    assert on_hand(org) == {org.a: 1}
    assert not ledger_mismatches()


def test_failed_multi_line_request_changes_nothing(org):
    other = org.post("/api/products", {"sku": "oil", "name": "Oil", "unit_id": org.unit}).json()["id"]
    act(org, "receive", "10")
    r = org.post("/api/stock/actions/dispatch", {"location_id": org.a, "items": [
        {"product_id": org.product, "quantity": "5"}, {"product_id": other, "quantity": "1"}]})
    assert r.status_code == 409
    assert on_hand(org)[org.a] == 10
    assert not ledger_mismatches()


def test_write_off_needs_reason_and_reversal_works_once(org):
    act(org, "receive", "10")
    assert act(org, "damage", "2").status_code == 422
    tx = act(org, "damage", "2", reason="Torn bag").json()["id"]
    assert org.post(f"/api/transactions/{tx}/reverse", {"reason": "Bag was fine"}).status_code == 201
    assert org.post(f"/api/transactions/{tx}/reverse", {"reason": "again"}).status_code == 409
    assert on_hand(org) == {org.a: 10}


@pytest.mark.parametrize("sql", ["UPDATE stock_movements SET quantity = 1", "DELETE FROM stock_movements",
                                 "DELETE FROM audit_logs"])
def test_history_is_append_only(org, sql):
    act(org, "receive", "1")
    with pytest.raises(DBAPIError), engine.begin() as c:
        c.execute(text(sql))


def test_organizations_are_isolated(client):
    one, two = make_org(client), make_org(client)
    act(one, "receive", "10")
    assert two.get("/api/stock").json()["total"] == 0
    assert two.get("/api/movements").json()["total"] == 0
    assert act(two, "receive", "1", location=one.a).status_code == 404
    assert two.post("/api/transactions/1/reverse", {"reason": "x"}).status_code in (404, 409)


def test_staff_permissions_and_login(client, org):
    email = "staff_" + org.email
    assert org.post("/api/users", {"full_name": "S", "email": email, "password": "password123",
                                   "role": "Staff"}).status_code == 201
    r = client.post("/api/auth/login", json={"email": email.upper(), "password": "password123"})
    staff = Api(client, r.json()["token"])
    staff.a, staff.product = org.a, org.product
    assert act(staff, "receive", "1").status_code == 201
    assert act(staff, "loss", "1", reason="x").status_code == 403
    assert staff.post("/api/warehouses", {"code": "z", "name": "Z"}).status_code == 403
    assert staff.get("/api/users").status_code == 403
    assert client.get("/api/stock").status_code == 401


def test_login_is_rate_limited(client, org):
    bad = {"email": org.email, "password": "wrong-password"}
    codes = [client.post("/api/auth/login", json=bad).status_code for _ in range(6)]
    assert codes == [401] * 5 + [429]


def test_dashboard_and_bad_input(org):
    act(org, "receive", "20")
    d = org.get("/api/dashboard").json()
    assert d["low_stock_count"] == 1 and d["products"] == 1 and d["recent"][0]["product"] == "Rice"
    assert act(org, "receive", "-5").status_code == 422
    assert act(org, "receive", "0.00001").status_code == 422
    assert org.post("/api/products", {"sku": "RICE", "name": "Dup", "unit_id": org.unit}).status_code == 409
    assert org.get("/api/products", params={"search": "%"}).json()["total"] == 0
