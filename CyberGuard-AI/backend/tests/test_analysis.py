import io

import pytest

from app.ml.dataset import FEATURES, sample_csv_text
from app.ml.engine import evaluate_rules, risk_score
from tests.conftest import API, auth


@pytest.fixture(scope="module")
def uploaded(client, analyst):
    csv_text = sample_csv_text(n_rows=60, seed=11)
    resp = client.post(
        f"{API}/analysis/upload",
        files={"file": ("traffic.csv", io.BytesIO(csv_text.encode()), "text/csv")},
        headers=auth(analyst))
    assert resp.status_code == 200, resp.text
    return resp.json()


def test_csv_upload_records_and_export(client, analyst, uploaded):
    assert uploaded["row_count"] == 60
    assert uploaded["summary"]["total"] == 60
    assert uploaded["preview"]

    sessions = client.get(f"{API}/analysis/sessions", headers=auth(analyst))
    assert sessions.status_code == 200 and sessions.json()["total"] >= 1

    records = client.get(f"{API}/analysis/sessions/{uploaded['id']}/records",
                         params={"page_size": 5, "sort": "-risk_score"},
                         headers=auth(analyst))
    assert records.status_code == 200
    body = records.json()
    assert body["total"] == 60 and len(body["items"]) == 5
    record = body["items"][0]
    assert record["prediction"]["label"] in ("BENIGN", "BOT")
    assert record["prediction"]["engine"] == "random-forest"
    assert record["anomaly"]["engine"] == "isolation-forest"
    assert record["risk"]["level"] in ("low", "medium", "high", "critical")
    assert isinstance(record["risk"]["factors"], list)
    assert isinstance(record["rules"], list)

    bots = client.get(f"{API}/analysis/sessions/{uploaded['id']}/records",
                      params={"label": "BOT"}, headers=auth(analyst))
    assert all(r["prediction"]["label"] == "BOT" for r in bots.json()["items"])

    export = client.get(f"{API}/analysis/sessions/{uploaded['id']}/export.csv",
                        headers=auth(analyst))
    assert export.status_code == 200
    assert "predicted_label" in export.text
    assert export.text.count("\n") >= 60


def test_upload_validation_rejects_bad_files(client, analyst, viewer):
    not_csv = client.post(f"{API}/analysis/upload",
                          files={"file": ("evil.txt", io.BytesIO(b"hello"), "text/plain")},
                          headers=auth(analyst))
    assert not_csv.status_code == 400

    garbage = client.post(f"{API}/analysis/upload",
                          files={"file": ("bad.csv", io.BytesIO(b"a,b,c\n1,2,3\n"), "text/csv")},
                          headers=auth(analyst))
    assert garbage.status_code == 400

    viewer_upload = client.post(
        f"{API}/analysis/upload",
        files={"file": ("t.csv", io.BytesIO(sample_csv_text(10).encode()), "text/csv")},
        headers=auth(viewer))
    assert viewer_upload.status_code == 403


def test_predict_single(client, viewer):
    features = {f: 100.0 for f in FEATURES}
    features.update({"SYN Flag Count": 8, "ACK Flag Count": 0,
                     "Total Backward Packets": 0, "Total Fwd Packets": 50,
                     "Average Packet Size": 60, "Flow Packets/s": 900})
    resp = client.post(f"{API}/analysis/predict", json={"features": features},
                       headers=auth(viewer))
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["prediction"]["label"] in ("BENIGN", "BOT")
    rule_ids = {r["rule"] for r in body["rules"]}
    assert "syn_flood_pattern" in rule_ids
    assert "no_backward_packets" in rule_ids
    assert body["risk"]["score"] > 0


def test_rules_and_risk_units():
    hits = evaluate_rules({"SYN Flag Count": 9, "ACK Flag Count": 1,
                           "RST Flag Count": 6, "Flow Bytes/s": -5})
    ids = {h["rule"] for h in hits}
    assert {"syn_flood_pattern", "rst_storm", "invalid_values"} <= ids
    assert all(h["description"] and h["severity"] for h in hits)

    risk = risk_score("BOT", 0.95, True, hits, ["missing column: X"])
    assert risk["level"] in ("high", "critical")
    assert risk["score"] == min(sum(f["points"] for f in risk["factors"]), 100)
    clean = risk_score("BENIGN", 0.99, False, [], [])
    assert clean["score"] == 0 and clean["level"] == "low"


def test_sample_csv_endpoint_removed(client, viewer):
    resp = client.get(f"{API}/analysis/sample-csv", headers=auth(viewer))
    assert resp.status_code == 404


def test_dashboard_and_events(client, analyst, uploaded):
    dash = client.get(f"{API}/dashboard/summary", headers=auth(analyst))
    assert dash.status_code == 200
    body = dash.json()
    assert body["total_records"] >= 60
    assert set(body["risk_distribution"]) == {"low", "medium", "high", "critical"}
    assert body["feature_importance"]
    assert "live" in body and "total_requests" in body["live"]

    events = client.get(f"{API}/events", params={"page_size": 5}, headers=auth(analyst))
    assert events.status_code == 200
    if events.json()["items"]:
        event = events.json()["items"][0]
        filtered = client.get(f"{API}/events", params={"severity": event["severity"]},
                              headers=auth(analyst))
        assert all(e["severity"] == event["severity"] for e in filtered.json()["items"])
        patched = client.patch(f"{API}/events/{event['id']}",
                               json={"status": "acknowledged"}, headers=auth(analyst))
        assert patched.json()["status"] == "acknowledged"
