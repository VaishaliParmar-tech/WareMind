"""Write-off approval, notifications and CSV reports."""
import uuid

from conftest import Api
from test_app import act, ledger_mismatches, on_hand


def staff_of(org, role="Staff"):
    email = f"{uuid.uuid4().hex[:8]}@example.com"
    org.post("/api/users", {"email": email, "full_name": "Sam", "password": "long-password-1", "role": role})
    token = org.client.post("/api/auth/login", json={"email": email, "password": "long-password-1"}).json()["token"]
    other = Api(org.client, token)
    other.a, other.b, other.product = org.a, org.b, org.product
    return other


def ask(who, qty="2", key="writeoff-key-1"):
    return who.post("/api/writeoffs", {"location_id": who.a, "kind": "damage", "reason": "Torn bag",
                                       "items": [{"product_id": who.product, "quantity": qty}]}, key)


def test_staff_request_then_manager_approves_once(org):
    act(org, "receive", "10")
    staff = staff_of(org)
    assert act(staff, "damage", "2", reason="Torn bag").status_code == 403
    first = ask(staff).json()["ids"]
    assert ask(staff).json()["ids"] == first and ask(staff, "3").status_code == 409
    assert on_hand(org) == {org.a: 10}
    url = f"/api/writeoffs/{first[0]}/approve"
    assert staff.post(url, key="approve-key-1").status_code == 403
    manager = staff_of(org, "Manager")
    assert manager.post(url, key="approve-key-1").status_code == 200
    assert manager.post(url, key="approve-key-1").status_code == 200  # retry
    assert manager.post(url, key="approve-key-2").status_code == 409
    assert on_hand(org) == {org.a: 8} and not ledger_mismatches()


def test_manager_cannot_approve_own_request_and_reject_changes_nothing(org):
    act(org, "receive", "10")
    manager = staff_of(org, "Manager")
    mine = ask(manager).json()["ids"][0]
    assert manager.post(f"/api/writeoffs/{mine}/approve", key="approve-own-1").status_code == 403
    assert org.post(f"/api/writeoffs/{mine}/reject").status_code == 200
    assert org.post(f"/api/writeoffs/{mine}/approve", key="approve-late-1").status_code == 409
    assert on_hand(org) == {org.a: 10}


def test_approval_fails_when_stock_is_gone(org):
    act(org, "receive", "1")
    mine = ask(org, "5").json()["ids"][0]
    assert org.post(f"/api/writeoffs/{mine}/approve", key="approve-short1").status_code == 409
    assert org.get("/api/writeoffs").json()["items"][0]["status"] == "pending"


def test_notifications_follow_the_current_state(org):
    act(org, "receive", "10")
    ask(org)
    labels = [n["label"] for n in org.get("/api/notifications").json()]
    assert "Write-offs waiting for approval" in labels
    assert "Write-offs waiting for approval" not in [n["label"] for n in staff_of(org).get("/api/notifications").json()]


def test_csv_reports(org):
    org.post("/api/products", {"sku": "x-1", "name": "=HYPERLINK(1)", "unit_id": org.unit, "reorder_point": "5"})
    act(org, "receive", "10")
    for name in ("stock", "low-stock", "movements", "purchases", "sales"):
        r = org.get(f"/api/reports/{name}")
        assert r.status_code == 200 and r.headers["content-type"].startswith("text/csv"), name
    assert "'=HYPERLINK(1)" in org.get("/api/reports/low-stock").text
    assert "Rice" in org.get("/api/reports/stock").text
    assert org.get("/api/reports/nothing").status_code == 404


def test_sign_up_can_be_switched_off(client, monkeypatch):
    from app.core.config import get_settings
    monkeypatch.setattr(get_settings(), "allow_registration", False)
    r = client.post("/api/auth/register", json={"organization_name": "O", "full_name": "A",
                                                 "email": "closed@example.com", "password": "password123"})
    assert r.status_code == 403


def test_hosting_database_address_is_accepted():
    from app.core.config import Settings
    s = Settings(database_url="postgresql://u:p@h/db", secret_key="x" * 32)
    assert s.database_url == "postgresql+psycopg://u:p@h/db"
