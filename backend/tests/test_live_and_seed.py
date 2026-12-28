"""Real-time live traffic, env-only admin seed, unlimited CSV upload."""
import io
import time

from app.core.config import settings
from app.core.security import hash_password
from app.database.session import SessionLocal
from app.ml.dataset import sample_csv_text
from app.models.models import AnalysisSession, Notification, Role, User
from tests.conftest import API, auth


def test_seed_admin_login_and_demo_removed(client):
    # Plant legacy fake data, then seed must clean it.
    db = SessionLocal()
    try:
        role = db.query(Role).filter(Role.name == "Viewer").first()
        legacy_email = "admin@" + "cyberguard" + ".local"
        if not db.query(User).filter(User.email == legacy_email).first():
            db.add(User(email=legacy_email, full_name="Legacy Demo",
                        hashed_password=hash_password("whatever123"), role_id=role.id))
        db.add(AnalysisSession(filename="sample_traffic.csv", row_count=1,
                               columns=[], preview=[], status="completed", is_sample=True))
        db.add(Notification(title="Welcome to CyberGuard AI", body="old"))
        db.commit()
    finally:
        db.close()

    # Admin creation is environment-only: give the seed test-only values.
    settings.admin_email = "seed-admin@test.local"
    settings.admin_password = "SeedTestPassword123!"
    import seed as seed_module
    seed_module.seed()

    db = SessionLocal()
    try:
        assert db.query(User).filter(User.email == legacy_email).first() is None
        assert db.query(AnalysisSession).filter(
            AnalysisSession.is_sample.is_(True)).count() == 0
        assert db.query(Notification).filter(
            Notification.title == "Welcome to CyberGuard AI").count() == 0
        admin = db.query(User).filter(User.email == settings.admin_email).first()
        assert admin is not None and admin.role_name == "Administrator" and admin.is_active
    finally:
        db.close()

    login = client.post(f"{API}/auth/login",
                        json={"email": settings.admin_email,
                              "password": settings.admin_password})
    assert login.status_code == 200, login.text
    assert login.json()["user"]["role"] == "Administrator"


def test_live_traffic_records_real_requests(client, analyst):
    marker = "/api/v1/health"
    assert client.get(marker).status_code == 200
    items = []
    for _ in range(50):
        resp = client.get(f"{API}/live/recent?limit=50", headers=auth(analyst))
        assert resp.status_code == 200, resp.text
        items = resp.json()["items"]
        if any(i["path"].startswith(marker) for i in items):
            break
        time.sleep(0.1)
    assert items, "live traffic should record real requests"
    row = next(i for i in items if i["path"].startswith(marker))
    assert row["method"] == "GET" and row["status_code"] == 200
    assert row["risk_level"] in ("low", "medium", "high", "critical")
    assert "x.x" in row["ip_truncated"] or row["ip_truncated"] == "masked"

    summary = client.get(f"{API}/live/summary", headers=auth(analyst))
    assert summary.status_code == 200
    body = summary.json()
    assert body["total_requests"] >= 1
    assert "not packet capture" in body["note"]
    assert set(body["risk_counts"]) == {"low", "medium", "high", "critical"}


def test_upload_no_row_limit(client, analyst):
    # 6000 rows exceeds the old 5000-row cap; must be fully analysed.
    csv_text = sample_csv_text(n_rows=6000, seed=5)
    resp = client.post(
        f"{API}/analysis/upload",
        files={"file": ("big.csv", io.BytesIO(csv_text.encode()), "text/csv")},
        headers=auth(analyst))
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["row_count"] == 6000
    assert body["summary"]["total"] == 6000


def test_live_timeseries_filters_and_extended_summary(client, analyst):
    assert client.get("/api/v1/health").status_code == 200
    import time as _t
    body = None
    for _ in range(50):
        resp = client.get(f"{API}/live/summary?minutes=15", headers=auth(analyst))
        assert resp.status_code == 200, resp.text
        body = resp.json()
        if body["total_requests"] >= 1:
            break
        _t.sleep(0.1)
    for key in ("total_bytes", "requests_per_second", "threats_flagged", "flagged_ips",
                "signature_counts", "top_sources", "data_since", "retention_rows"):
        assert key in body, key
    ts = client.get(f"{API}/live/timeseries?minutes=15", headers=auth(analyst))
    assert ts.status_code == 200, ts.text
    buckets = ts.json()["buckets"]
    assert buckets and all(set(b) >= {"inbound", "clean", "high_risk", "bytes"} for b in buckets)
    assert sum(b["inbound"] for b in buckets) >= 1
    ssh = client.get(f"{API}/live/recent?protocol=ssh", headers=auth(analyst))
    assert ssh.status_code == 200 and ssh.json()["items"] == []
    assert "only real HTTP/S" in ssh.json()["protocol_note"]
    found = client.get(f"{API}/live/recent?search=health", headers=auth(analyst))
    assert found.status_code == 200
    assert all("health" in i["path"] or "health" in str(i["rules"]).lower()
               for i in found.json()["items"])
