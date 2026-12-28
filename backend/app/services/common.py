"""Serializers, audit logging, pagination helpers."""
from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.models.models import AuditLog, User


def iso(dt: datetime | None) -> str | None:
    """ISO timestamp with timezone. Stored datetimes are UTC; naive values
    must be marked as UTC or browsers parse them as local time."""
    if not dt:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.isoformat()


def user_out(user: User) -> dict:
    return {"id": user.id, "email": user.email, "full_name": user.full_name,
            "role": user.role_name, "is_active": user.is_active,
            "created_at": iso(user.created_at)}


def session_out(s, summary: dict | None = None) -> dict:
    out = {"id": s.id, "filename": s.filename, "row_count": s.row_count,
           "columns": s.columns or [], "preview": s.preview or [],
           "status": s.status, "message": s.message, "is_sample": bool(s.is_sample),
           "user_id": s.user_id, "created_at": iso(s.created_at)}
    if summary is not None:
        out["summary"] = summary
    return out


def record_out(r) -> dict:
    p, a = r.prediction, r.anomaly
    return {
        "id": r.id, "session_id": r.session_id, "row_index": r.row_index,
        "features": r.features or {},
        "data_quality_issues": r.data_quality_issues or [],
        "prediction": {"label": p.label, "confidence": p.confidence, "engine": p.engine} if p else None,
        "anomaly": {"is_anomaly": bool(a.is_anomaly), "score": a.score, "engine": a.engine,
                    "explanation": a.explanation} if a else None,
        "rules": (p.rules or []) if p else [],
        "risk": {"score": p.risk_score, "level": p.risk_level, "factors": p.risk_factors or [],
                 "note": "Transparent points score (0-100), not a probability."} if p else None,
        "created_at": iso(r.created_at),
    }


def event_out(e) -> dict:
    return {"id": e.id, "timestamp": iso(e.timestamp), "event_type": e.event_type,
            "source": e.source, "severity": e.severity, "status": e.status,
            "session_id": e.session_id, "record_id": e.record_id,
            "investigation_id": e.investigation_id, "detail": e.detail,
            "created_at": iso(e.created_at)}


def investigation_out(inv, notes: list | None = None, session_summary: dict | None = None) -> dict:
    out = {"id": inv.id, "title": inv.title, "description": inv.description,
           "severity": inv.severity, "status": inv.status,
           "recommendations": inv.recommendations, "session_id": inv.session_id,
           "created_by": inv.created_by, "created_at": iso(inv.created_at),
           "updated_at": iso(inv.updated_at)}
    if notes is not None:
        out["notes"] = [{"id": n.id, "investigation_id": n.investigation_id, "body": n.body,
                         "author_email": n.author_email, "created_at": iso(n.created_at)}
                        for n in notes]
    if session_summary is not None:
        out["session_summary"] = session_summary
    return out


def report_out(r) -> dict:
    return {"id": r.id, "title": r.title, "format": r.format, "session_id": r.session_id,
            "investigation_id": r.investigation_id, "created_by": r.created_by,
            "created_at": iso(r.created_at),
            "download_url": f"/api/v1/reports/{r.id}/download"}


def log_audit(db: Session, user: User | None, action: str, detail: str = "") -> None:
    db.add(AuditLog(user_id=user.id if user else None,
                    user_email=user.email if user else "", action=action, detail=detail[:2000]))


def paginate(query, page: int, page_size: int) -> tuple[list, int]:
    page = max(page, 1)
    page_size = min(max(page_size, 1), 200)
    total = query.count()
    items = query.offset((page - 1) * page_size).limit(page_size).all()
    return items, total
