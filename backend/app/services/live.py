"""Real-time live traffic: every real HTTP request to this server is
recorded and analysed with a transparent rule + risk engine.

This is real server traffic (requests that actually hit CyberGuard),
not simulated data and not packet capture of a local network.
Client IPs are stored only hashed + truncated for privacy.
"""
from __future__ import annotations

import hashlib
import re
from collections import Counter
from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from app.models.models import LiveTraffic
from app.services.common import iso
from app.websocket.manager import manager

RETENTION = 5000
# Platform health checks (Render polls /health every few seconds) are
# infrastructure noise, not user traffic -- never record or count them.
HEALTH_PATHS = ("/health", "/api/v1/health")


def is_health_path(path: str) -> bool:
    clean = (path or "").split("?")[0].rstrip("/") or "/"
    return clean in HEALTH_PATHS
_SENSITIVE = ("/admin", "/auth/login", "/auth/register", "/models/train")
_SCANNER_UA = re.compile(r"(sqlmap|nikto|nmap|masscan|zgrab|dirbuster|gobuster|hydra|metasploit)", re.I)
_PROBE_PATH = re.compile(r"(\.env|wp-admin|wp-login|phpmyadmin|\.php$|\.git/|\.\./|/etc/passwd|actuator|solr|jenkins)", re.I)
_BOT_UA = re.compile(r"(bot|crawler|spider|scrapy|curl|wget|python-requests|go-http|okhttp)", re.I)


def ip_fingerprint(ip: str) -> tuple[str, str]:
    digest = hashlib.sha256((ip or "unknown").encode()).hexdigest()[:16]
    parts = (ip or "").split(".")
    truncated = f"{parts[0]}.{parts[1]}.x.x" if len(parts) == 4 else "masked"
    return digest, truncated


def ua_family(ua: str) -> str:
    u = ua or ""
    if _SCANNER_UA.search(u):
        return "scanner"
    for name, pat in [("Edge", r"Edg/"), ("Chrome", r"Chrome/"),
                      ("Firefox", r"Firefox/"), ("Safari", r"Safari/"),
                      ("curl", r"curl/"), ("python", r"python")]:
        if re.search(pat, u, re.I):
            return name
    if _BOT_UA.search(u):
        return "bot"
    return "browser" if u else "unknown"


def analyse_request(*, method: str, path: str, status_code: int, duration_ms: float,
                    request_bytes: int, user_agent: str, requests_last_60s: int,
                    error_rate_60s: float) -> dict:
    """Transparent rules + points risk score from real request features."""
    rules: list[dict] = []
    factors: list[dict] = []

    def hit(rule: str, desc: str, severity: str, points: float) -> None:
        rules.append({"rule": rule, "description": desc, "severity": severity})
        factors.append({"factor": rule, "points": points, "detail": desc})

    if requests_last_60s >= 120:
        hit("request_flood", f"{requests_last_60s} requests from this client in 60s (flood pattern)", "high", 30)
    elif requests_last_60s >= 60:
        hit("high_request_rate", f"{requests_last_60s} requests from this client in 60s", "medium", 18)
    elif requests_last_60s >= 30:
        hit("elevated_request_rate", f"{requests_last_60s} requests from this client in 60s", "low", 8)
    if _PROBE_PATH.search(path):
        hit("probe_path", f"Request to commonly probed path {path}", "high", 30)
    if _SCANNER_UA.search(user_agent or ""):
        hit("scanner_user_agent", "User agent matches a known scanning tool", "high", 25)
    if status_code in (401, 403) and any(s in path for s in _SENSITIVE):
        hit("auth_failure_sensitive", f"{status_code} on sensitive path {path}", "medium", 15)
    elif status_code >= 400:
        hit("error_response", f"Server returned {status_code}", "low", 5)
    if error_rate_60s >= 0.5 and requests_last_60s >= 10:
        hit("high_error_rate", f"{error_rate_60s:.0%} of this client's last-60s requests errored", "medium", 15)
    if request_bytes >= 10 * 1024 * 1024:
        hit("very_large_payload", f"Request payload {request_bytes / 1048576:.1f} MB", "low", 5)
    if method in ("DELETE", "PUT", "PATCH") and status_code >= 400:
        hit("failed_write_method", f"Failed {method} request", "low", 5)
    if duration_ms >= 5000:
        hit("slow_response", f"Response took {duration_ms:.0f} ms", "low", 3)

    score = float(min(sum(f["points"] for f in factors), 100))
    level = "low" if score < 25 else "medium" if score < 50 else "high" if score < 75 else "critical"
    return {"rules": rules, "risk_score": score, "risk_level": level,
            "risk_factors": factors, "is_anomaly": score >= 50}


def live_out(row: LiveTraffic) -> dict:
    return {"id": row.id, "timestamp": iso(row.timestamp), "method": row.method,
            "path": row.path, "status_code": row.status_code,
            "duration_ms": round(row.duration_ms, 1), "response_bytes": row.response_bytes,
            "request_bytes": row.request_bytes, "ip_truncated": row.ip_truncated,
            "user_agent_family": row.user_agent_family,
            "requests_last_60s": row.requests_last_60s,
            "error_rate_60s": round(row.error_rate_60s, 3),
            "rules": row.rules or [], "risk_score": row.risk_score,
            "risk_level": row.risk_level, "risk_factors": row.risk_factors or [],
            "is_anomaly": bool(row.is_anomaly)}


def record_request(db: Session, *, method: str, path: str, status_code: int,
                   duration_ms: float, response_bytes: int, request_bytes: int,
                   client_ip: str, user_agent: str) -> dict:
    if is_health_path(path):
        return {"skipped": "health-check"}
    ip_hash, ip_truncated = ip_fingerprint(client_ip)
    since = datetime.now(timezone.utc) - timedelta(seconds=60)
    recent = (db.query(LiveTraffic)
              .filter(LiveTraffic.ip_hash == ip_hash, LiveTraffic.timestamp >= since).all())
    requests_last_60s = len(recent) + 1
    errors = sum(1 for r in recent if r.status_code >= 400) + (1 if status_code >= 400 else 0)
    error_rate = errors / requests_last_60s
    verdict = analyse_request(method=method, path=path, status_code=status_code,
                              duration_ms=duration_ms, request_bytes=request_bytes,
                              user_agent=user_agent, requests_last_60s=requests_last_60s,
                              error_rate_60s=error_rate)
    row = LiveTraffic(method=method, path=path[:1024], status_code=status_code,
                      duration_ms=duration_ms, response_bytes=response_bytes,
                      request_bytes=request_bytes, ip_hash=ip_hash,
                      ip_truncated=ip_truncated, user_agent_family=ua_family(user_agent),
                      requests_last_60s=requests_last_60s, error_rate_60s=error_rate,
                      **verdict)
    db.add(row)
    db.commit()
    db.refresh(row)
    # Retention cap: keep only the newest RETENTION rows.
    total = db.query(LiveTraffic).count()
    if total > RETENTION:
        stale = (db.query(LiveTraffic.id).order_by(LiveTraffic.id.desc())
                 .offset(RETENTION).all())
        if stale:
            db.query(LiveTraffic).filter(
                LiveTraffic.id.in_([s[0] for s in stale])).delete(synchronize_session=False)
            db.commit()
    payload = live_out(row)
    manager.publish("live_traffic",
                    f"{method} {path} -> {status_code} (risk {verdict['risk_level']})",
                    payload)
    return payload


def _aware(ts):
    return ts.replace(tzinfo=ts.tzinfo or timezone.utc) if ts else None


def live_summary(db: Session, minutes: int = 60) -> dict:
    now = datetime.now(timezone.utc)
    since = now - timedelta(minutes=minutes)
    rows = [r for r in db.query(LiveTraffic).filter(LiveTraffic.timestamp >= since).all()
            if not is_health_path(r.path)]
    last_min = [r for r in rows if _aware(r.timestamp) and _aware(r.timestamp) >= now - timedelta(seconds=60)]
    total = len(rows)
    errors = sum(1 for r in rows if r.status_code >= 400)
    risk = Counter(r.risk_level for r in rows)
    paths = Counter(r.path for r in rows)
    signatures = Counter()
    for r in rows:
        for rule in (r.rules or []):
            name = rule.get("rule", "unknown")
            if name != "error_response":  # generic low-severity noise, not a threat signature
                signatures[name] += 1
    flagged = [r for r in rows if r.risk_level in ("high", "critical") or r.is_anomaly]
    flagged_sources = Counter(r.ip_truncated for r in flagged)
    top_sources = Counter(r.ip_truncated for r in rows)
    earliest = db.query(LiveTraffic).order_by(LiveTraffic.timestamp.asc()).first()
    return {
        "window_minutes": minutes,
        "total_requests": total,
        "requests_per_minute": len(last_min),
        "requests_per_second": round(len(last_min) / 60, 3),
        "total_bytes": sum((r.request_bytes or 0) + (r.response_bytes or 0) for r in rows),
        "request_bytes": sum(r.request_bytes or 0 for r in rows),
        "response_bytes": sum(r.response_bytes or 0 for r in rows),
        "error_count": errors,
        "error_percent": round(100 * errors / total, 1) if total else 0.0,
        "avg_latency_ms": round(sum(r.duration_ms for r in rows) / total, 1) if total else 0.0,
        "anomalies": sum(1 for r in rows if r.is_anomaly),
        "threats_flagged": len(flagged),
        "flagged_ips": len({r.ip_hash for r in flagged}),
        "flagged_sources": [{"ip": ip, "count": c} for ip, c in flagged_sources.most_common(8)],
        "risk_counts": {k: risk.get(k, 0) for k in ("low", "medium", "high", "critical")},
        "signature_counts": [{"signature": s, "count": c} for s, c in signatures.most_common(10)],
        "top_paths": [{"path": p, "count": c} for p, c in paths.most_common(8)],
        "top_sources": [{"ip": ip, "count": c} for ip, c in top_sources.most_common(8)],
        "unique_clients": len({r.ip_hash for r in rows}),
        "data_since": iso(earliest.timestamp) if earliest else None,
        "retention_rows": RETENTION,
        "note": ("Real HTTP traffic to this CyberGuard server, analysed live. "
                 "This is not packet capture of your local network."),
    }


def live_timeseries(db: Session, minutes: int = 60) -> dict:
    """Real request buckets over the window; empty buckets are real zeros."""
    now = datetime.now(timezone.utc)
    since = now - timedelta(minutes=minutes)
    bucket_minutes = 1 if minutes <= 15 else 2 if minutes <= 60 else 30 if minutes <= 1440 else 360
    n_buckets = max(1, int(minutes / bucket_minutes))
    rows = [r for r in db.query(LiveTraffic).filter(LiveTraffic.timestamp >= since).all()
            if not is_health_path(r.path)]
    buckets = []
    for i in range(n_buckets):
        start = since + timedelta(minutes=i * bucket_minutes)
        end = start + timedelta(minutes=bucket_minutes)
        in_bucket = [r for r in rows if _aware(r.timestamp) and start <= _aware(r.timestamp) < end]
        buckets.append({
            "time": iso(start),
            "label": start.strftime("%H:%M") if minutes <= 1440 else start.strftime("%d %b %H:%M"),
            "inbound": len(in_bucket),
            "clean": sum(1 for r in in_bucket if r.risk_level == "low" and r.status_code < 400),
            "high_risk": sum(1 for r in in_bucket if r.risk_level in ("high", "critical")),
            "errors": sum(1 for r in in_bucket if r.status_code >= 400),
            "bytes": sum((r.request_bytes or 0) + (r.response_bytes or 0) for r in in_bucket),
        })
    earliest = db.query(LiveTraffic).order_by(LiveTraffic.timestamp.asc()).first()
    return {"window_minutes": minutes, "bucket_minutes": bucket_minutes, "buckets": buckets,
            "data_since": iso(earliest.timestamp) if earliest else None,
            "retention_rows": RETENTION,
            "note": "Real recorded requests only; empty buckets are real zeros."}
