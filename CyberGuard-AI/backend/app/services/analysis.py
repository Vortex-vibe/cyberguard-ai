"""CSV ingestion + multi-engine analysis persistence."""
from __future__ import annotations

import io
import math
import re
from pathlib import Path

import pandas as pd
from sqlalchemy.orm import Session

from app.ml.dataset import FEATURES
from app.ml.engine import engine
from app.models.models import (
    AnalysisSession, AnomalyResult, Notification, Prediction, SecurityEvent,
    TrafficRecord, User,
)
from app.websocket.manager import manager


def _normalize(header: str) -> str:
    h = str(header).strip().lower().replace("_", " ")
    h = re.sub(r"[^a-z0-9/ ]+", " ", h)
    return re.sub(r"\s+", " ", h).strip()


# Canonical feature -> accepted normalized header variants (CIC-IDS2017 style)
_VARIANTS: dict[str, list[str]] = {
    "Flow Duration": ["flow duration"],
    "Total Fwd Packets": ["total fwd packets", "total forward packets", "tot fwd pkts"],
    "Total Backward Packets": ["total backward packets", "total bwd packets", "tot bwd pkts"],
    "Total Length of Fwd Packets": ["total length of fwd packets", "total length of fwd packet", "totlen fwd pkts"],
    "Total Length of Bwd Packets": ["total length of bwd packets", "total length of bwd packet", "totlen bwd pkts"],
    "Flow Bytes/s": ["flow bytes/s", "flow bytes s", "flow bytess", "flow bytes"],
    "Flow Packets/s": ["flow packets/s", "flow packets s", "flow packetss", "flow packets"],
    "Flow IAT Mean": ["flow iat mean"],
    "Fwd IAT Mean": ["fwd iat mean", "forward iat mean"],
    "Bwd IAT Mean": ["bwd iat mean", "backward iat mean"],
    "Packet Length Mean": ["packet length mean", "pkt len mean"],
    "Packet Length Std": ["packet length std", "pkt len std"],
    "SYN Flag Count": ["syn flag count", "syn flag cnt"],
    "ACK Flag Count": ["ack flag count", "ack flag cnt"],
    "PSH Flag Count": ["psh flag count", "psh flag cnt"],
    "RST Flag Count": ["rst flag count", "rst flag cnt"],
    "Average Packet Size": ["average packet size", "avg packet size", "packet size average"],
    "Init_Win_bytes_forward": ["init win bytes forward", "init win bytes fwd"],
    "Init_Win_bytes_backward": ["init win bytes backward", "init win bytes bwd"],
    "Active Mean": ["active mean"],
    "Idle Mean": ["idle mean"],
}
_HEADER_MAP = {variant: canonical for canonical, variants in _VARIANTS.items() for variant in variants}
_HEADER_MAP.update({_normalize(f): f for f in FEATURES})


def map_headers(columns: list[str]) -> dict[str, str]:
    """Original header -> canonical feature (only recognised ones)."""
    return {c: _HEADER_MAP[_normalize(c)] for c in columns if _normalize(c) in _HEADER_MAP}


def parse_csv(content: bytes) -> tuple[list[dict], list[list[str]], list[str], int, str | None]:
    """Returns (feature rows, data-quality issues per row, columns, total rows, cap message)."""
    try:
        df = pd.read_csv(io.BytesIO(content))
    except Exception as exc:
        raise ValueError(f"Could not parse CSV: {exc}") from exc
    if df.empty or len(df.columns) == 0:
        raise ValueError("CSV file is empty or has no header row.")
    mapping = map_headers([str(c) for c in df.columns])
    if len(mapping) < 5:
        raise ValueError(
            "CSV does not look like CIC-IDS2017-style flow data: only "
            f"{len(mapping)} recognised feature column(s). Expected columns such as "
            + ", ".join(FEATURES[:6]) + ", ...")
    total_rows = len(df)
    message = None  # no row limit
    rows: list[dict] = []
    issues: list[list[str]] = []
    inverse = {v: k for k, v in mapping.items()}
    for _, raw in df.iterrows():
        features: dict[str, float] = {}
        row_issues: list[str] = []
        for feature in FEATURES:
            source = inverse.get(feature)
            if source is None:
                features[feature] = 0.0
                row_issues.append(f"missing column: {feature}")
                continue
            value = raw[source]
            try:
                number = float(value)
                if math.isnan(number) or math.isinf(number):
                    raise ValueError
            except (TypeError, ValueError):
                number = 0.0
                row_issues.append(f"non-numeric value in {feature}: {value!r}")
            if number < 0:
                row_issues.append(f"negative value in {feature}: {number}")
            features[feature] = number
        rows.append(features)
        issues.append(row_issues)
    columns = [str(c).strip() for c in df.columns]
    return rows, issues, columns, total_rows, message


def _chunk_rows(df, mapping: dict[str, str]) -> tuple[list[dict], list[list[str]]]:
    inverse = {v: k for k, v in mapping.items()}
    rows, issues = [], []
    columns = {f: (df[inverse[f]].tolist() if f in inverse else None) for f in FEATURES}
    for i in range(len(df)):
        features, row_issues = {}, []
        for feature in FEATURES:
            col = columns[feature]
            if col is None:
                features[feature] = 0.0
                row_issues.append(f"missing column: {feature}")
                continue
            value = col[i]
            try:
                number = float(value)
                if math.isnan(number) or math.isinf(number):
                    raise ValueError
            except (TypeError, ValueError):
                number = 0.0
                row_issues.append(f"non-numeric value in {feature}: {value!r}")
            if number < 0:
                row_issues.append(f"negative value in {feature}: {number}")
            features[feature] = number
        rows.append(features)
        issues.append(row_issues)
    return rows, issues


def _persist_batch(db: Session, session: AnalysisSession, rows: list[dict],
                   issues: list[list[str]], start_index: int) -> tuple[int, int]:
    """Analyse + batch-insert one chunk. Returns (bot_count, anomaly_count)."""
    results = engine.predict_rows(rows, issues)
    records = [TrafficRecord(session_id=session.id, row_index=start_index + i,
                             features=features, data_quality_issues=row_issues)
               for i, (features, row_issues) in enumerate(zip(rows, issues))]
    db.add_all(records)
    db.flush()  # assigns ids for FK rows
    bot_count = anomaly_count = 0
    for idx, (record, result) in enumerate(zip(records, results)):
        pred, anom, risk = result["prediction"], result["anomaly"], result["risk"]
        db.add(Prediction(record_id=record.id, label=pred["label"], confidence=pred["confidence"],
                          engine=pred["engine"], rules=result["rules"],
                          risk_score=risk["score"], risk_level=risk["level"],
                          risk_factors=risk["factors"]))
        db.add(AnomalyResult(record_id=record.id, is_anomaly=anom["is_anomaly"],
                             score=anom["score"], engine=anom["engine"],
                             explanation=anom["explanation"]))
        bot_count += 1 if pred["label"] == "BOT" else 0
        anomaly_count += 1 if anom["is_anomaly"] else 0
        if pred["label"] == "BOT" or risk["level"] in ("high", "critical"):
            db.add(SecurityEvent(
                event_type="bot_detected" if pred["label"] == "BOT" else "high_risk_flow",
                source="analysis-engine",
                severity=risk["level"] if risk["level"] in ("high", "critical") else "medium",
                status="open", session_id=session.id, record_id=record.id,
                detail=(f"Row {start_index + idx}: label={pred['label']} confidence={pred['confidence']:.2f} "
                        f"anomaly={anom['is_anomaly']} risk={risk['level']} ({risk['score']:.0f}/100) "
                        f"rules={[r['rule'] for r in result['rules']]}")))
    db.commit()
    return bot_count, anomaly_count


def analyse_csv_file(db: Session, user: User | None, filename: str,
                     path: str | Path, chunk_rows: int = 2000) -> AnalysisSession:
    """Stream a CSV from disk in chunks — no file-size or row limit.

    Publishes real-time `analysis_progress` websocket events per chunk.
    """
    try:
        reader = pd.read_csv(path, chunksize=chunk_rows)
        first = next(reader)
    except StopIteration:
        raise ValueError("CSV file is empty or has no header row.")
    except Exception as exc:
        raise ValueError(f"Could not parse CSV: {exc}") from exc
    if len(first.columns) == 0:
        raise ValueError("CSV file is empty or has no header row.")
    mapping = map_headers([str(c) for c in first.columns])
    if len(mapping) < 5:
        raise ValueError(
            "CSV does not look like CIC-IDS2017-style flow data: only "
            f"{len(mapping)} recognised feature column(s). Expected columns such as "
            + ", ".join(FEATURES[:6]) + ", ...")
    columns = [str(c).strip() for c in first.columns]
    session = AnalysisSession(user_id=user.id if user else None, filename=filename,
                              row_count=0, columns=columns, preview=[],
                              status="processing", message=None, is_sample=False)
    db.add(session)
    db.commit()
    db.refresh(session)
    processed = bot_total = anomaly_total = 0
    preview: list[dict] = []

    def handle(df) -> None:
        nonlocal processed, bot_total, anomaly_total
        if df.empty:
            return
        rows, issues = _chunk_rows(df, mapping)
        if not preview:
            preview.extend({k: row[k] for k in FEATURES[:6]} for row in rows[:5])
        bots, anomalies = _persist_batch(db, session, rows, issues, processed)
        processed += len(rows)
        bot_total += bots
        anomaly_total += anomalies
        manager.publish("analysis_progress",
                        f"Analysing {filename}: {processed} rows processed",
                        {"session_id": session.id, "filename": filename,
                         "rows_processed": processed, "bot": bot_total,
                         "anomalies": anomaly_total, "done": False})

    try:
        handle(first)
        for chunk in reader:
            handle(chunk)
    except Exception:
        session.status = "failed"
        db.commit()
        raise
    if processed == 0:
        db.delete(session)
        db.commit()
        raise ValueError("CSV file contains no data rows.")
    session.row_count = processed
    session.preview = preview
    session.status = "completed"
    if user:
        db.add(Notification(user_id=user.id, title="Analysis complete",
                            body=f"{filename}: {processed} rows analysed, {bot_total} classified BOT."))
    db.commit()
    db.refresh(session)
    manager.publish("analysis_progress", f"Analysis complete: {filename}",
                    {"session_id": session.id, "filename": filename,
                     "rows_processed": processed, "bot": bot_total,
                     "anomalies": anomaly_total, "done": True})
    manager.publish("analysis", f"Analysis complete: {filename}",
                    {"session_id": session.id, "rows": processed, "bot": bot_total})
    if bot_total:
        manager.publish("alert", f"{bot_total} BOT-classified flow(s) in {filename}",
                        {"session_id": session.id, "bot": bot_total})
    return session


def analyse_rows(db: Session, user: User | None, filename: str, rows: list[dict],
                 issues: list[list[str]], columns: list[str], message: str | None = None,
                 is_sample: bool = False) -> AnalysisSession:
    """Run all engines per row and persist session/records/predictions/events."""
    preview = [{k: row[k] for k in FEATURES[:6]} for row in rows[:5]]
    session = AnalysisSession(
        user_id=user.id if user else None, filename=filename, row_count=len(rows),
        columns=columns, preview=preview, status="completed", message=message,
        is_sample=is_sample)
    db.add(session)
    db.commit()
    db.refresh(session)
    bot_count = 0
    for offset in range(0, len(rows), 2000):
        bots, _ = _persist_batch(db, session, rows[offset:offset + 2000],
                                 issues[offset:offset + 2000], offset)
        bot_count += bots
    if user:
        db.add(Notification(user_id=user.id, title="Analysis complete",
                            body=f"{filename}: {len(rows)} rows analysed, {bot_count} classified BOT."))
    db.commit()
    db.refresh(session)
    manager.publish("analysis", f"Analysis complete: {filename}",
                    {"session_id": session.id, "rows": len(rows), "bot": bot_count})
    if bot_count:
        manager.publish("alert", f"{bot_count} BOT-classified flow(s) in {filename}",
                        {"session_id": session.id, "bot": bot_count})
    return session

def session_summary(db: Session, session_id: int) -> dict:
    from sqlalchemy import func

    label_counts = dict(
        db.query(Prediction.label, func.count(Prediction.id))
        .join(TrafficRecord, Prediction.record_id == TrafficRecord.id)
        .filter(TrafficRecord.session_id == session_id)
        .group_by(Prediction.label).all())
    risk_counts = dict(
        db.query(Prediction.risk_level, func.count(Prediction.id))
        .join(TrafficRecord, Prediction.record_id == TrafficRecord.id)
        .filter(TrafficRecord.session_id == session_id)
        .group_by(Prediction.risk_level).all())
    anomalies = (db.query(AnomalyResult).join(TrafficRecord)
                 .filter(TrafficRecord.session_id == session_id,
                         AnomalyResult.is_anomaly.is_(True)).count())
    risk = {k: int(risk_counts.get(k, 0)) for k in ("low", "medium", "high", "critical")}
    return {"total": int(sum(label_counts.values())),
            "benign": int(label_counts.get("BENIGN", 0)),
            "bot": int(label_counts.get("BOT", 0)),
            "anomalies": anomalies, "risk_distribution": risk}
