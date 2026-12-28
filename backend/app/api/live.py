"""Live traffic endpoints: real requests to this server, analysed live."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.database.session import get_db
from app.models.models import LiveTraffic, User
from app.services.live import is_health_path, live_out, live_summary, live_timeseries

router = APIRouter(prefix="/live", tags=["live-traffic"])
NOTE = ("Real HTTP traffic to this CyberGuard server, analysed live. "
        "This is not packet capture of your local network.")


@router.get("/recent")
def recent(limit: int = Query(100, ge=1, le=500),
           minutes: int = Query(10080, ge=1, le=10080),
           protocol: str = Query("all"),
           search: str = Query(""),
           flagged_only: bool = Query(False),
           user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if protocol.lower() not in ("all", "http", "https", "http/s"):
        # Only HTTP/S traffic reaches this server; other protocols have no data.
        return {"items": [], "total": 0, "note": NOTE,
                "protocol_note": f"No {protocol} traffic is captured by this server; only real HTTP/S requests are recorded."}
    since = datetime.now(timezone.utc) - timedelta(minutes=minutes)
    q = db.query(LiveTraffic).filter(LiveTraffic.timestamp >= since)
    if flagged_only:
        q = q.filter(LiveTraffic.risk_level.in_(["high", "critical"]))
    rows = [r for r in q.order_by(LiveTraffic.id.desc()).limit(2000).all()
            if not is_health_path(r.path)]
    if search:
        needle = search.lower()
        rows = [r for r in rows if needle in r.path.lower() or needle in r.method.lower()
                or needle in (r.ip_truncated or "").lower()
                or needle in (r.user_agent_family or "").lower()
                or any(needle in str(rule.get("rule", "")).lower() for rule in (r.rules or []))]
    rows = rows[:limit]
    return {"items": [live_out(r) for r in rows], "total": len(rows), "note": NOTE}


@router.get("/summary")
def summary(minutes: int = Query(60, ge=1, le=10080),
            user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return live_summary(db, minutes=minutes)


@router.get("/timeseries")
def timeseries(minutes: int = Query(60, ge=1, le=10080),
               user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return live_timeseries(db, minutes=minutes)
