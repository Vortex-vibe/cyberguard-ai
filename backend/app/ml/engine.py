"""ML engines: RandomForest classifier, IsolationForest anomaly detector,
deterministic rule engine, and transparent point-based risk scoring.

Each engine is reported separately. The risk score is a transparent
points total (0-100) with listed factors -- it is never a probability.
"""
from __future__ import annotations

import json
import threading
from datetime import datetime, timezone
from pathlib import Path

import joblib
import numpy as np
from sklearn.ensemble import IsolationForest, RandomForestClassifier
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score, precision_score, recall_score
from sklearn.model_selection import train_test_split

from app.core.config import settings
from app.ml.dataset import FEATURES, LABELS, generate_dataset

# ---------------------------------------------------------------- rules
# Configurable rule list: (id, description, severity, predicate)
RULES = [
    ("syn_flood_pattern", "High SYN flag count relative to ACKs (possible SYN flood / scanning)",
     "high", lambda f: f.get("SYN Flag Count", 0) >= 5 and f.get("SYN Flag Count", 0) > f.get("ACK Flag Count", 0)),
    ("rst_storm", "Elevated RST flag count (connection resets / scanning)",
     "medium", lambda f: f.get("RST Flag Count", 0) >= 4),
    ("tiny_packets_high_rate", "Very small packets at a high packet rate (beaconing / flood pattern)",
     "high", lambda f: f.get("Average Packet Size", 9999) < 120 and f.get("Flow Packets/s", 0) > 200),
    ("huge_flow_bytes", "Extremely high flow byte rate (possible exfiltration or flood)",
     "medium", lambda f: f.get("Flow Bytes/s", 0) > 5_000_000),
    ("no_backward_packets", "Many forward packets with zero backward packets (one-way traffic)",
     "high", lambda f: f.get("Total Backward Packets", 0) == 0 and f.get("Total Fwd Packets", 0) >= 10),
    ("extreme_iat", "Extremely regular/short inter-arrival time (automated beaconing pattern)",
     "medium", lambda f: 0 < f.get("Flow IAT Mean", 1e9) < 100 and f.get("Total Fwd Packets", 0) >= 10),
    ("zero_window_backward", "Zero initial window bytes backward with substantial forward traffic",
     "low", lambda f: f.get("Init_Win_bytes_backward", 1) == 0 and f.get("Total Fwd Packets", 0) >= 10),
    ("invalid_values", "Negative or otherwise invalid feature values present",
     "medium", lambda f: any(v < 0 for v in f.values())),
]
_SEVERITY_POINTS = {"critical": 15, "high": 10, "medium": 5, "low": 2}


def evaluate_rules(features: dict) -> list[dict]:
    hits = []
    for rule_id, description, severity, predicate in RULES:
        try:
            if predicate(features):
                hits.append({"rule": rule_id, "description": description, "severity": severity})
        except Exception:
            continue
    return hits


_IDX = {f: i for i, f in enumerate(FEATURES)}


def evaluate_rules_batch(X) -> list[list[dict]]:
    """Vectorised twin of evaluate_rules for a full feature matrix.

    Same predicates/outputs as evaluate_rules when every feature is
    present (the CSV path); only hit rows get dicts built.
    """
    def col(name):
        return X[:, _IDX[name]]

    masks = [
        (col("SYN Flag Count") >= 5) & (col("SYN Flag Count") > col("ACK Flag Count")),
        col("RST Flag Count") >= 4,
        (col("Average Packet Size") < 120) & (col("Flow Packets/s") > 200),
        col("Flow Bytes/s") > 5_000_000,
        (col("Total Backward Packets") == 0) & (col("Total Fwd Packets") >= 10),
        (col("Flow IAT Mean") > 0) & (col("Flow IAT Mean") < 100) & (col("Total Fwd Packets") >= 10),
        (col("Init_Win_bytes_backward") == 0) & (col("Total Fwd Packets") >= 10),
        (X < 0).any(axis=1),
    ]
    hits: list[list[dict]] = [[] for _ in range(len(X))]
    for (rule_id, description, severity, _pred), mask in zip(RULES, masks):
        entry = {"rule": rule_id, "description": description, "severity": severity}
        for i in np.flatnonzero(mask):
            hits[int(i)].append(entry)
    return hits


def risk_score(label: str, confidence: float, is_anomaly: bool,
               rules: list[dict], data_quality_issues: list[str]) -> dict:
    """Transparent points model. Returns {score, level, factors}."""
    factors: list[dict] = []

    def add(factor: str, points: float, detail: str) -> None:
        if points:
            factors.append({"factor": factor, "points": points, "detail": detail})

    if label == "BOT":
        add("ml_bot_label", 40, "Random Forest classified the flow as BOT")
        band = 20 if confidence >= 0.9 else 15 if confidence >= 0.75 else 10 if confidence >= 0.6 else 5
        add("ml_confidence_band", band, f"BOT confidence {confidence:.2f}")
    elif confidence < 0.6:
        add("ml_low_confidence_benign", 5, f"BENIGN but low confidence {confidence:.2f}")
    if is_anomaly:
        add("anomaly_detected", 20, "Isolation Forest flagged the flow as anomalous")
    rule_points = min(sum(_SEVERITY_POINTS.get(r["severity"], 0) for r in rules), 30)
    if rule_points:
        add("rule_hits", rule_points, f"{len(rules)} rule(s) matched: " + ", ".join(r["rule"] for r in rules))
    dq_points = min(2 * len(data_quality_issues), 10)
    if dq_points:
        add("data_quality", dq_points, f"{len(data_quality_issues)} data-quality issue(s)")
    score = float(min(sum(f["points"] for f in factors), 100))
    level = "low" if score < 25 else "medium" if score < 50 else "high" if score < 75 else "critical"
    return {"score": score, "level": level, "factors": factors,
            "note": "Transparent points score (0-100), not a probability."}


# ---------------------------------------------------------------- engine
class MLEngine:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self.rf: RandomForestClassifier | None = None
        self.iso: IsolationForest | None = None
        self.info: dict | None = None
        self.contamination: float = settings.anomaly_contamination

    # paths ------------------------------------------------------------
    @property
    def _dir(self) -> Path:
        return settings.model_path

    def _paths(self) -> tuple[Path, Path, Path]:
        return self._dir / "random_forest.joblib", self._dir / "isolation_forest.joblib", self._dir / "model_info.json"

    # training ---------------------------------------------------------
    def train(self, n_rows: int = 4000) -> dict:
        with self._lock:
            return self._train_locked(n_rows)

    def _train_locked(self, n_rows: int = 4000) -> dict:
        df = generate_dataset(n_rows=n_rows, seed=42)
        X, y = df[FEATURES].to_numpy(dtype=float), df["Label"].to_numpy()
        X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=0.2, random_state=42, stratify=y)
        rf = RandomForestClassifier(n_estimators=120, random_state=42, n_jobs=-1, class_weight="balanced")
        rf.fit(X_tr, y_tr)
        pred = rf.predict(X_te)
        iso = IsolationForest(n_estimators=100, contamination=self.contamination, random_state=42, n_jobs=-1)
        iso.fit(X_tr)
        cm = confusion_matrix(y_te, pred, labels=LABELS).tolist()
        importance = sorted(
            ({"feature": f, "importance": round(float(v), 4)} for f, v in zip(FEATURES, rf.feature_importances_)),
            key=lambda d: d["importance"], reverse=True)
        now = datetime.now(timezone.utc)
        info = {
            "version": f"rf-{now.strftime('%Y%m%d%H%M%S')}",
            "algorithm": "RandomForestClassifier (120 trees) + IsolationForest (100 trees)",
            "labels": LABELS,
            "features": FEATURES,
            "metrics": {
                "accuracy": round(float(accuracy_score(y_te, pred)), 4),
                "precision": round(float(precision_score(y_te, pred, pos_label="BOT", zero_division=0)), 4),
                "recall": round(float(recall_score(y_te, pred, pos_label="BOT", zero_division=0)), 4),
                "f1": round(float(f1_score(y_te, pred, pos_label="BOT", zero_division=0)), 4),
                "confusion_matrix": cm,
                "confusion_matrix_labels": LABELS,
                "holdout_rows": int(len(y_te)),
                "train_rows": int(len(y_tr)),
            },
            "feature_importance": importance,
            "dataset": ("Deterministically simulated CIC-IDS2017-style sample "
                        f"({n_rows} rows, BENIGN/BOT, seeded) -- NOT the real CIC-IDS2017 dataset."),
            "limitations": ("Trained on simulated data; metrics describe performance on a held-out "
                            "simulated split only and do not estimate real-world detection rates. "
                            "Retrain on real labelled traffic before any operational use."),
            "contamination": self.contamination,
            "trained_at": now.isoformat(),
            "status": "active",
        }
        rf_path, iso_path, info_path = self._paths()
        joblib.dump(rf, rf_path)
        joblib.dump(iso, iso_path)
        info_path.write_text(json.dumps(info, indent=2), encoding="utf-8")
        self.rf, self.iso, self.info = rf, iso, info
        return info

    def set_contamination(self, contamination: float) -> dict:
        """Retrain the isolation forest with a new contamination value."""
        self.contamination = float(contamination)
        info = self.train()
        return {"contamination": self.contamination,
                "note": "Isolation Forest retrained with the new contamination value."}

    # loading ----------------------------------------------------------
    def ensure_loaded(self) -> dict:
        if self.rf is not None and self.iso is not None and self.info is not None:
            return self.info
        with self._lock:
            if self.rf is not None and self.info is not None:
                return self.info
            rf_path, iso_path, info_path = self._paths()
            if rf_path.exists() and iso_path.exists() and info_path.exists():
                try:
                    self.rf = joblib.load(rf_path)
                    self.iso = joblib.load(iso_path)
                    self.info = json.loads(info_path.read_text(encoding="utf-8"))
                    self.contamination = float(self.info.get("contamination", self.contamination))
                    return self.info
                except Exception:
                    self.rf = self.iso = self.info = None
            return self._train_locked()

    def model_info(self) -> dict:
        return self.ensure_loaded()

    # inference --------------------------------------------------------
    def predict_rows(self, rows: list[dict], data_quality: list[list[str]] | None = None,
                     matrix=None) -> list[dict]:
        """Multi-engine result per row; engines reported separately.

        `matrix` (rows x FEATURES float array, CSV fast path) skips the
        per-cell dict extraction and enables vectorised rule evaluation.
        """
        self.ensure_loaded()
        if not rows:
            return []
        if matrix is not None:
            X = np.nan_to_num(np.asarray(matrix, dtype=float), nan=0.0, posinf=0.0, neginf=0.0)
            batch_rules = evaluate_rules_batch(X)
        else:
            X = np.array([[float(r.get(f, 0.0) or 0.0) for f in FEATURES] for r in rows], dtype=float)
            X = np.nan_to_num(X, nan=0.0, posinf=0.0, neginf=0.0)
            batch_rules = None
        proba = self.rf.predict_proba(X)
        classes = list(self.rf.classes_)
        anomaly_flags = self.iso.predict(X)          # -1 anomaly, 1 normal
        anomaly_scores = -self.iso.decision_function(X)  # higher = more anomalous
        results = []
        for i, features in enumerate(rows):
            best = int(np.argmax(proba[i]))
            label, confidence = str(classes[best]), float(proba[i][best])
            is_anomaly = bool(anomaly_flags[i] == -1)
            rules = batch_rules[i] if batch_rules is not None else evaluate_rules(features)
            issues = (data_quality[i] if data_quality and i < len(data_quality) else [])
            results.append({
                "prediction": {"label": label, "confidence": round(confidence, 4),
                               "engine": "random-forest"},
                "anomaly": {
                    "is_anomaly": is_anomaly,
                    "score": round(float(anomaly_scores[i]), 4),
                    "engine": "isolation-forest",
                    "explanation": ("Isolation Forest isolated this flow unusually quickly, "
                                    "indicating it differs from typical training traffic."
                                    if is_anomaly else
                                    "Flow is within the range of typical training traffic."),
                },
                "rules": rules,
                "risk": risk_score(label, confidence, is_anomaly, rules, issues),
            })
        return results


engine = MLEngine()
