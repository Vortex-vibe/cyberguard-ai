"""Self-contained test setup: temp SQLite + temp model/report dirs,
set via env BEFORE the app is imported."""
import os
import tempfile

_TMP = tempfile.mkdtemp(prefix="cyberguard-tests-")
os.environ["DATABASE_URL"] = f"sqlite:///{_TMP}/test.db"
os.environ["MODEL_DIR"] = f"{_TMP}/trained_models"
os.environ["REPORT_DIR"] = f"{_TMP}/generated_reports"
os.environ["JWT_SECRET"] = "test-secret"
os.environ["RATE_LIMIT_PER_MINUTE"] = "100000"
os.environ.pop("GEMINI_API_KEY", None)
os.environ.pop("REDIS_URL", None)

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402

API = "/api/v1"
PASSWORD = "TestPassword123!"  # test-only fixture password


@pytest.fixture(scope="session")
def client():
    with TestClient(app) as test_client:
        yield test_client


def _register(client, email, name):
    resp = client.post(f"{API}/auth/register",
                       json={"email": email, "password": PASSWORD, "full_name": name})
    assert resp.status_code == 200, resp.text
    return resp.json()


@pytest.fixture(scope="session")
def admin(client):
    data = _register(client, "admin@test.local", "Test Admin")  # first user = Administrator
    assert data["user"]["role"] == "Administrator"
    return data


@pytest.fixture(scope="session")
def analyst(client, admin):
    data = _register(client, "analyst@test.local", "Test Analyst")
    assert data["user"]["role"] == "Viewer"  # registration default
    headers = {"Authorization": f"Bearer {admin['access_token']}"}
    resp = client.patch(f"{API}/admin/users/{data['user']['id']}",
                        json={"role": "Analyst"}, headers=headers)
    assert resp.status_code == 200, resp.text
    login = client.post(f"{API}/auth/login",
                        json={"email": "analyst@test.local", "password": PASSWORD})
    assert login.json()["user"]["role"] == "Analyst"
    return login.json()


@pytest.fixture(scope="session")
def viewer(client, admin, analyst):
    data = _register(client, "viewer@test.local", "Test Viewer")
    assert data["user"]["role"] == "Viewer"
    return data


def auth(data):
    return {"Authorization": f"Bearer {data['access_token']}"}
