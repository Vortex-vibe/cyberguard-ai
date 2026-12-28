import io

from app.ml.dataset import sample_csv_text
from tests.conftest import API, auth


def _upload(client, analyst):
    resp = client.post(
        f"{API}/analysis/upload",
        files={"file": ("platform.csv", io.BytesIO(sample_csv_text(40, seed=3).encode()),
                        "text/csv")},
        headers=auth(analyst))
    assert resp.status_code == 200, resp.text
    return resp.json()


def test_investigations_crud_notes_and_report(client, analyst, viewer):
    session = _upload(client, analyst)
    created = client.post(f"{API}/investigations",
                          json={"title": "Beaconing hunt", "description": "Check BOT flows",
                                "severity": "high", "session_id": session["id"]},
                          headers=auth(analyst))
    assert created.status_code == 200, created.text
    inv_id = created.json()["id"]

    note = client.post(f"{API}/investigations/{inv_id}/notes",
                       json={"body": "Correlated with DNS logs."}, headers=auth(analyst))
    assert note.status_code == 200

    detail = client.get(f"{API}/investigations/{inv_id}", headers=auth(viewer))
    assert detail.status_code == 200
    assert detail.json()["notes"][0]["body"] == "Correlated with DNS logs."
    assert detail.json()["session_summary"]["total"] == 40

    patched = client.patch(f"{API}/investigations/{inv_id}",
                           json={"status": "investigating",
                                 "recommendations": "Isolate host."},
                           headers=auth(analyst))
    assert patched.json()["status"] == "investigating"

    attached = client.post(f"{API}/investigations/{inv_id}/attach",
                           json={"session_id": session["id"]}, headers=auth(analyst))
    assert attached.status_code == 200

    for fmt in ("pdf", "docx"):
        report = client.get(f"{API}/investigations/{inv_id}/report.{fmt}",
                            headers=auth(analyst))
        assert report.status_code == 200 and len(report.content) > 1000


def test_reports_generate_and_download(client, analyst):
    session = _upload(client, analyst)
    for fmt in ("pdf", "docx"):
        created = client.post(f"{API}/reports",
                              json={"session_id": session["id"], "format": fmt,
                                    "title": f"Test Report {fmt}"},
                              headers=auth(analyst))
        assert created.status_code == 200, created.text
        report = created.json()
        assert report["download_url"].endswith(f"/reports/{report['id']}/download")
        download = client.get(f"{API}/reports/{report['id']}/download",
                              headers=auth(analyst))
        assert download.status_code == 200 and len(download.content) > 1000
    listing = client.get(f"{API}/reports", headers=auth(analyst))
    assert len(listing.json()["items"]) >= 2


def test_model_current_metrics_and_train_auth(client, admin, analyst):
    current = client.get(f"{API}/models/current", headers=auth(analyst))
    assert current.status_code == 200, current.text
    body = current.json()
    metrics = body["metrics"]
    for key in ("accuracy", "precision", "recall", "f1", "confusion_matrix"):
        assert key in metrics
    assert 0 <= metrics["accuracy"] <= 1
    assert body["feature_importance"] and body["limitations"]
    assert "simulated" in body["dataset"].lower()

    assert client.post(f"{API}/models/train", headers=auth(analyst)).status_code == 403
    trained = client.post(f"{API}/models/train", headers=auth(admin))
    assert trained.status_code == 200 and trained.json()["metrics"]["accuracy"] > 0.5

    models = client.get(f"{API}/models", headers=auth(analyst))
    assert models.json()["items"]


def test_anomaly_summary_and_config_auth(client, admin, analyst):
    _upload(client, analyst)
    summary = client.get(f"{API}/anomaly/summary", headers=auth(analyst))
    assert summary.status_code == 200
    assert summary.json()["total"] >= 40 and "trend" in summary.json()

    config = client.get(f"{API}/anomaly/config", headers=auth(analyst))
    assert 0 < config.json()["contamination"] < 0.5

    blocked = client.put(f"{API}/anomaly/config", json={"contamination": 0.1},
                         headers=auth(analyst))
    assert blocked.status_code == 403
    updated = client.put(f"{API}/anomaly/config", json={"contamination": 0.08},
                         headers=auth(admin))
    assert updated.status_code == 200
    assert updated.json()["contamination"] == 0.08


def test_notifications(client, analyst):
    _upload(client, analyst)  # creates an "Analysis complete" notification
    items = client.get(f"{API}/notifications", headers=auth(analyst)).json()["items"]
    assert items
    read = client.post(f"{API}/notifications/{items[0]['id']}/read", headers=auth(analyst))
    assert read.json() == {"ok": True}


def test_websocket_hello(client, analyst):
    token = analyst["access_token"]
    with client.websocket_connect(f"/ws/events?token={token}") as ws:
        message = ws.receive_json()
        assert message["type"] == "hello"
        assert "live traffic" in message["stream"]
