"""The stock report by product, and history filtered by several kinds at once."""
from test_app import act


def row(org, query=""):
    return org.get(f"/api/stock/summary?{query}").json()["items"]


def test_stock_report_lists_every_product_with_its_state(org):
    assert [(r["status"], float(r["on_hand"])) for r in row(org)] == [("out_of_stock", 0)]
    act(org, "receive", "100")
    found = row(org)[0]
    assert found["status"] == "in_stock" and float(found["on_hand"]) == float(found["available"]) == 100
    assert float(row(org, f"location_id={org.b}")[0]["on_hand"]) == 0
    assert row(org, "status=out_of_stock") == [] and len(row(org, "status=in_stock")) == 1
    cards = {c["label"]: c["value"] for c in org.get("/api/highlights/stock").json()}
    assert cards["All products"] == 1 and cards["Out of stock"] == 0
    assert "SKU" in org.client.get("/api/reports/stock-summary", headers=org.headers).text.upper()


def test_history_accepts_several_kinds(org):
    act(org, "receive", "10")
    act(org, "damage", "1", reason="broken")
    kinds = lambda value: {m["movement_type"] for m in org.get(f"/api/movements?movement_type={value}").json()["items"]}
    assert kinds("damage,expiry,loss") == {"damage"}
    assert kinds("receipt,damage") == {"receipt", "damage"}
