"""Tests run on a real PostgreSQL database (locking and constraints matter).
Set TEST_DATABASE_URL to an EMPTY database: every table in it is dropped."""
import os
import uuid

import pytest

url = os.environ.get("TEST_DATABASE_URL", "postgresql+psycopg://waremind:waremind@localhost:5432/waremind_test")
assert url.rsplit("/", 1)[-1].endswith("_test"), "Refusing to run: the test database name must end in _test"
os.environ["DATABASE_URL"] = url
os.environ.setdefault("SECRET_KEY", "test-only-secret-key-0000000000000000")

from alembic import command  # noqa: E402
from alembic.config import Config  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import text  # noqa: E402

from app.core.database import engine  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture(scope="session", autouse=True)
def schema():
    with engine.begin() as c:
        c.execute(text("DROP SCHEMA public CASCADE; CREATE SCHEMA public"))
    command.upgrade(Config("alembic.ini"), "head")


class Api:
    def __init__(self, client, token):
        self.client, self.headers = client, {"Authorization": f"Bearer {token}"}

    def get(self, path, **kw):
        return self.client.get(path, headers=self.headers, **kw)

    def post(self, path, json=None, key=None):
        return self.client.post(path, json=json, headers={**self.headers, "Idempotency-Key": key or str(uuid.uuid4())})


@pytest.fixture
def client():
    return TestClient(app)


def make_org(client):
    email = f"{uuid.uuid4().hex[:8]}@example.com"
    r = client.post("/api/auth/register", json={"organization_name": "Org", "full_name": "Admin",
                                                 "email": email, "password": "password123"})
    assert r.status_code == 201, r.text
    api = Api(client, r.json()["token"])
    wh = api.post("/api/warehouses", {"code": "amd", "name": "Ahmedabad"}).json()["id"]
    a = api.post("/api/locations", {"warehouse_id": wh, "code": "rec", "name": "Receiving"}).json()["id"]
    b = api.post("/api/locations", {"warehouse_id": wh, "code": "sta", "name": "Storage A"}).json()["id"]
    unit = next(u["id"] for u in api.get("/api/lookups").json()["units"] if u["code"] == "KG")
    product = api.post("/api/products", {"sku": "rice", "name": "Rice", "unit_id": unit, "reorder_point": 50}).json()["id"]
    api.email, api.a, api.b, api.product, api.unit = email, a, b, product, unit
    return api


@pytest.fixture
def org(client):
    return make_org(client)
