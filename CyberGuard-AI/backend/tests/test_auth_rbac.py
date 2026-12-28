from tests.conftest import API, PASSWORD, auth


def test_health(client):
    resp = client.get(f"{API}/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok" and body["database"] == "ok"
    assert "version" in body and "uptime_seconds" in body
    system = client.get(f"{API}/health/system")
    assert system.status_code == 200 and "checks" in system.json()


def test_register_login_refresh_me(client, admin):
    login = client.post(f"{API}/auth/login",
                        json={"email": "admin@test.local", "password": PASSWORD})
    assert login.status_code == 200
    assert login.json()["user"]["role"] == "Administrator"

    bad = client.post(f"{API}/auth/login",
                      json={"email": "admin@test.local", "password": "wrong-password"})
    assert bad.status_code == 401

    refreshed = client.post(f"{API}/auth/refresh",
                            json={"refresh_token": login.json()["refresh_token"]})
    assert refreshed.status_code == 200
    assert refreshed.json()["access_token"]

    me = client.get(f"{API}/auth/me", headers=auth(login.json()))
    assert me.status_code == 200 and me.json()["email"] == "admin@test.local"

    patched = client.patch(f"{API}/auth/me", json={"full_name": "Renamed Admin"},
                           headers=auth(login.json()))
    assert patched.json()["full_name"] == "Renamed Admin"

    assert client.get(f"{API}/auth/me").status_code == 401


def test_rbac_viewer_read_only(client, viewer, analyst, admin):
    # Viewer blocked from writes
    resp = client.post(f"{API}/investigations", json={"title": "Nope"},
                       headers=auth(viewer))
    assert resp.status_code == 403
    # Viewer can read and chat
    assert client.get(f"{API}/investigations", headers=auth(viewer)).status_code == 200
    chat = client.post(f"{API}/assistant/chat",
                       json={"message": "What is botnet beaconing?"}, headers=auth(viewer))
    assert chat.status_code == 200
    # Analyst can write
    created = client.post(f"{API}/investigations", json={"title": "Analyst case"},
                          headers=auth(analyst))
    assert created.status_code == 200
    # Non-admin blocked from admin endpoints; admin allowed
    assert client.get(f"{API}/admin/users", headers=auth(analyst)).status_code == 403
    users = client.get(f"{API}/admin/users", headers=auth(admin))
    assert users.status_code == 200 and len(users.json()["items"]) >= 3
    assert client.get(f"{API}/admin/stats", headers=auth(admin)).status_code == 200
    assert client.get(f"{API}/admin/audit-logs", headers=auth(admin)).status_code == 200
