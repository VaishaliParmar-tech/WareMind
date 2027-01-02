import pytest

from app.core import email
from app.core.config import get_settings


@pytest.fixture
def outbox(monkeypatch):
    sent = []
    monkeypatch.setattr(get_settings(), "brevo_api_key", "test-key")
    monkeypatch.setattr(get_settings(), "alert_from_email", "alerts@example.com")
    monkeypatch.setattr(email, "send", lambda to, subject, text, html: sent.append((to, subject, text, html)))
    return sent


def move(org, action, quantity):
    body = {"location_id": org.a, "items": [{"product_id": org.product, "quantity": quantity}]}
    r = org.post(f"/api/stock/actions/{action}", body)
    assert r.status_code < 300, r.text


def test_one_email_each_time_a_product_runs_low(org, outbox):
    move(org, "receive", "100")
    assert outbox == []
    move(org, "dispatch", "60")  # 40 left, reorder at 50
    move(org, "dispatch", "5")
    assert len(outbox) == 1 and outbox[0][0] == [org.email] and "Rice" in outbox[0][2] and "<b>Rice</b>" in outbox[0][3]
    move(org, "receive", "100")
    move(org, "dispatch", "100")
    assert len(outbox) == 2


def test_a_failed_email_keeps_the_stock_change_and_tries_again(org, outbox, monkeypatch):
    def broken(*_):
        raise OSError("no network")
    good = email.send
    move(org, "receive", "100")
    monkeypatch.setattr(email, "send", broken)
    move(org, "dispatch", "60")
    assert float(org.get("/api/stock").json()["items"][0]["on_hand"]) == 40
    monkeypatch.setattr(email, "send", good)
    move(org, "dispatch", "1")
    assert len(outbox) == 1


def test_off_without_settings(org, monkeypatch):
    monkeypatch.setattr(email, "send", lambda *_: pytest.fail("should not send"))
    move(org, "receive", "10")
