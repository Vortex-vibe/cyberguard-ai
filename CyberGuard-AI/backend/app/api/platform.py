"""Dashboard, health, events, investigations, anomaly, models, reports,
notifications and admin endpoints."""
from __future__ import annotations

import time
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import FileResponse
from sqlalchemy import func, or_, text
from sqlalchemy.orm import Session, joinedload

from app.api.deps import get_current_user, require_admin, require_write
from app.core.config import settings
from app.database.session import get_db
from app.ml.engine import engine
from app.models.models import (
    AnalysisSession, AnomalyResult, AuditLog, Investigation, InvestigationNote,
    ModelVersion, Notification, Prediction, Report, Role, SecurityEvent,
    TrafficRecord, User,
)
from app.reports import academic, generator
from app.schemas.schemas import (
    AdminUserPatch, AnomalyConfigIn, AttachIn, EventPatch, InvestigationIn,
    InvestigationPatch, NoteIn, ReportIn,
)
from app.services.analysis import session_summary
from app.services.live import live_summary
from app.services.common import (
    event_out, investigation_out, iso, log_audit, paginate, record_out,
    report_out, user_out,
)
from app.websocket.manager import manager

router = APIRouter(tags=["platform"])
_STARTED = time.time()


# ---------------------------------------------------------------- health
def _db_ok(db: Session) -> bool:
    try:
        db.execute(text("SELECT 1"))
        return True
    except Exception:
        return False


def _redis_status() -> str:
    if not settings.redis_url:
        return "not-configured (in-process fallback)"
    try:
        import redis

        redis.from_url(settings.redis_url, socket_connect_timeout=1).ping()
        return "ok"
    except Exception:
        return "unavailable (in-process fallback)"


@router.get("/health")
def health(db: Session = Depends(get_db)):
    model_ready = (settings.model_path / "model_info.json").exists() or engine.info is not None
    return {"status": "ok" if _db_ok(db) else "degraded",
            "database": "ok" if _db_ok(db) else "error",
            "redis": _redis_status(),
            "model": "ready" if model_ready else "will-train-on-first-use",
            "version": settings.version,
            "uptime_seconds": round(time.time() - _STARTED, 1)}


@router.get("/health/system")
def health_system(db: Session = Depends(get_db)):
    counts = {"users": db.query(User).count(), "sessions": db.query(AnalysisSession).count(),
              "records": db.query(TrafficRecord).count(), "events": db.query(SecurityEvent).count(),
              "investigations": db.query(Investigation).count(),
              "reports": db.query(Report).count()}
    checks = {"database": "ok" if _db_ok(db) else "error", "redis": _redis_status(),
              "model": "ready" if (settings.model_path / "model_info.json").exists() else "will-train-on-first-use",
              "storage": "ok" if settings.report_path.exists() else "error"}
    return {"status": "ok" if checks["database"] == "ok" else "degraded",
            "checks": checks, "counts": counts}


# ---------------------------------------------------------------- dashboard
@router.get("/dashboard/summary")
def dashboard_summary(days: int = Query(30, ge=1, le=365),
                      user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    since = datetime.now(timezone.utc) - timedelta(days=days)
    preds = (db.query(Prediction).join(TrafficRecord)
             .filter(TrafficRecord.created_at >= since).all())
    anomalies = (db.query(AnomalyResult)
                 .filter(AnomalyResult.is_anomaly.is_(True),
                         AnomalyResult.created_at >= since).count())
    risk = {"low": 0, "medium": 0, "high": 0, "critical": 0}
    for p in preds:
        risk[p.risk_level] = risk.get(p.risk_level, 0) + 1
    activity_counter = Counter(
        (r.created_at.date().isoformat() if r.created_at else "")
        for r in db.query(TrafficRecord).filter(TrafficRecord.created_at >= since).all())
    info = engine.model_info()
    recent_events = (db.query(SecurityEvent).order_by(SecurityEvent.timestamp.desc())
                     .limit(10).all())
    recent_investigations = (db.query(Investigation)
                             .order_by(Investigation.created_at.desc()).limit(5).all())
    return {
        "total_records": len(preds),
        "benign": sum(1 for p in preds if p.label == "BENIGN"),
        "bot": sum(1 for p in preds if p.label == "BOT"),
        "anomalies": anomalies,
        "risk_distribution": risk,
        "recent_events": [event_out(e) for e in recent_events],
        "model_health": {"status": info.get("status"), "version": info.get("version"),
                         "algorithm": info.get("algorithm"), "metrics": info.get("metrics"),
                         "trained_at": info.get("trained_at")},
        "system_health": health(db),
        "activity": [{"date": d, "count": c} for d, c in sorted(activity_counter.items()) if d],
        "classification_distribution": [
            {"label": "BENIGN", "count": sum(1 for p in preds if p.label == "BENIGN")},
            {"label": "BOT", "count": sum(1 for p in preds if p.label == "BOT")}],
        "feature_importance": info.get("feature_importance", [])[:10],
        "recent_investigations": [investigation_out(i) for i in recent_investigations],
        "live": live_summary(db, minutes=60),
    }


# ---------------------------------------------------------------- events
@router.get("/events")
def list_events(search: str = "", type: str = "", severity: str = "", status: str = "",
                date_from: str = "", date_to: str = "", sort: str = "-timestamp",
                page: int = 1, page_size: int = 20,
                user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    query = db.query(SecurityEvent)
    if type:
        query = query.filter(SecurityEvent.event_type == type)
    if severity:
        query = query.filter(SecurityEvent.severity == severity)
    if status:
        query = query.filter(SecurityEvent.status == status)
    if search:
        query = query.filter(or_(SecurityEvent.detail.ilike(f"%{search}%"),
                                 SecurityEvent.event_type.ilike(f"%{search}%"),
                                 SecurityEvent.source.ilike(f"%{search}%")))
    for value, is_from in ((date_from, True), (date_to, False)):
        if value:
            try:
                parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
            except ValueError:
                raise HTTPException(status_code=400, detail=f"Invalid date: {value}")
            query = query.filter(SecurityEvent.timestamp >= parsed if is_from
                                 else SecurityEvent.timestamp <= parsed)
    query = query.order_by(SecurityEvent.timestamp.asc() if sort == "timestamp"
                           else SecurityEvent.timestamp.desc())
    items, total = paginate(query, page, page_size)
    return {"items": [event_out(e) for e in items], "total": total,
            "page": page, "page_size": page_size}


@router.get("/events/{event_id}")
def get_event(event_id: int, user: User = Depends(get_current_user),
              db: Session = Depends(get_db)):
    event = db.get(SecurityEvent, event_id)
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    return event_out(event)


@router.patch("/events/{event_id}")
def patch_event(event_id: int, payload: EventPatch, user: User = Depends(require_write),
                db: Session = Depends(get_db)):
    event = db.get(SecurityEvent, event_id)
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    if payload.status not in ("open", "acknowledged", "investigating", "resolved", "closed"):
        raise HTTPException(status_code=400, detail="Invalid event status")
    event.status = payload.status
    log_audit(db, user, "event.status", f"event={event_id} status={payload.status}")
    db.commit()
    db.refresh(event)
    return event_out(event)


# ---------------------------------------------------------------- investigations
@router.get("/investigations")
def list_investigations(search: str = "", status: str = "", page: int = 1,
                        page_size: int = 20, user: User = Depends(get_current_user),
                        db: Session = Depends(get_db)):
    query = db.query(Investigation).order_by(Investigation.created_at.desc())
    if status:
        query = query.filter(Investigation.status == status)
    if search:
        query = query.filter(or_(Investigation.title.ilike(f"%{search}%"),
                                 Investigation.description.ilike(f"%{search}%")))
    items, total = paginate(query, page, page_size)
    return {"items": [investigation_out(i) for i in items], "total": total,
            "page": page, "page_size": page_size}


@router.post("/investigations")
def create_investigation(payload: InvestigationIn, user: User = Depends(require_write),
                         db: Session = Depends(get_db)):
    if payload.session_id and not db.get(AnalysisSession, payload.session_id):
        raise HTTPException(status_code=404, detail="Analysis session not found")
    inv = Investigation(title=payload.title, description=payload.description,
                        severity=payload.severity, session_id=payload.session_id,
                        recommendations=payload.recommendations, created_by=user.id)
    db.add(inv)
    db.flush()
    log_audit(db, user, "investigation.create", payload.title)
    db.commit()
    db.refresh(inv)
    manager.publish("alert", f"Investigation created: {inv.title}", {"investigation_id": inv.id})
    return investigation_out(inv, notes=[])


def _get_investigation(db: Session, investigation_id: int) -> Investigation:
    inv = db.get(Investigation, investigation_id)
    if not inv:
        raise HTTPException(status_code=404, detail="Investigation not found")
    return inv


@router.get("/investigations/{investigation_id}")
def get_investigation(investigation_id: int, user: User = Depends(get_current_user),
                      db: Session = Depends(get_db)):
    inv = _get_investigation(db, investigation_id)
    notes = (db.query(InvestigationNote)
             .filter(InvestigationNote.investigation_id == inv.id)
             .order_by(InvestigationNote.created_at).all())
    summary = session_summary(db, inv.session_id) if inv.session_id else None
    return investigation_out(inv, notes=notes, session_summary=summary)


@router.patch("/investigations/{investigation_id}")
def patch_investigation(investigation_id: int, payload: InvestigationPatch,
                        user: User = Depends(require_write), db: Session = Depends(get_db)):
    inv = _get_investigation(db, investigation_id)
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(inv, field, value)
    log_audit(db, user, "investigation.update", f"id={inv.id}")
    db.commit()
    db.refresh(inv)
    return investigation_out(inv)


@router.post("/investigations/{investigation_id}/notes")
def add_note(investigation_id: int, payload: NoteIn, user: User = Depends(require_write),
             db: Session = Depends(get_db)):
    inv = _get_investigation(db, investigation_id)
    note = InvestigationNote(investigation_id=inv.id, author_id=user.id,
                             author_email=user.email, body=payload.body)
    db.add(note)
    db.commit()
    db.refresh(note)
    return {"id": note.id, "investigation_id": inv.id, "body": note.body,
            "author_email": note.author_email, "created_at": iso(note.created_at)}


@router.post("/investigations/{investigation_id}/attach")
def attach_session(investigation_id: int, payload: AttachIn,
                   user: User = Depends(require_write), db: Session = Depends(get_db)):
    inv = _get_investigation(db, investigation_id)
    if not db.get(AnalysisSession, payload.session_id):
        raise HTTPException(status_code=404, detail="Analysis session not found")
    inv.session_id = payload.session_id
    db.commit()
    db.refresh(inv)
    return investigation_out(inv, session_summary=session_summary(db, inv.session_id))


@router.get("/investigations/{investigation_id}/report.{fmt}")
def investigation_report(investigation_id: int, fmt: str,
                         user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if fmt not in ("pdf", "docx"):
        raise HTTPException(status_code=400, detail="Format must be pdf or docx")
    inv = _get_investigation(db, investigation_id)
    summary = session_summary(db, inv.session_id) if inv.session_id else {
        "total": 0, "benign": 0, "bot": 0, "anomalies": 0,
        "risk_distribution": {"low": 0, "medium": 0, "high": 0, "critical": 0}}
    notes = (db.query(InvestigationNote)
             .filter(InvestigationNote.investigation_id == inv.id).all())
    extra = [("Investigation", f"Title: {inv.title}\nSeverity: {inv.severity}\n"
                               f"Status: {inv.status}\nDescription: {inv.description}\n"
                               f"Recommendations: {inv.recommendations or 'See recommendations section.'}"),
             ("Investigation notes",
              "\n".join(f"- {n.author_email}: {n.body}" for n in notes) or "No notes recorded.")]
    title = f"Investigation Report: {inv.title}"
    path = generator.build_report(fmt, title, {"id": inv.id, "dataset": f"session {inv.session_id}"},
                                  summary, extra=extra,
                                  filename=generator.safe_filename(title, fmt))
    return FileResponse(path, filename=path.name)


# ---------------------------------------------------------------- anomaly
@router.get("/anomaly/summary")
def anomaly_summary(days: int = Query(30, ge=1, le=365),
                    user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    since = datetime.now(timezone.utc) - timedelta(days=days)
    rows = (db.query(AnomalyResult).filter(AnomalyResult.created_at >= since).all())
    trend_counter: dict[str, dict] = {}
    for r in rows:
        day = r.created_at.date().isoformat() if r.created_at else ""
        bucket = trend_counter.setdefault(day, {"date": day, "anomalies": 0, "total": 0})
        bucket["total"] += 1
        bucket["anomalies"] += 1 if r.is_anomaly else 0
    recent_records = (db.query(TrafficRecord)
                      .options(joinedload(TrafficRecord.prediction),
                               joinedload(TrafficRecord.anomaly))
                      .join(AnomalyResult, AnomalyResult.record_id == TrafficRecord.id)
                      .filter(AnomalyResult.is_anomaly.is_(True))
                      .order_by(TrafficRecord.created_at.desc()).limit(10).all())
    return {"total": len(rows), "anomalous": sum(1 for r in rows if r.is_anomaly),
            "trend": [trend_counter[d] for d in sorted(trend_counter) if d],
            "recent": [record_out(r) for r in recent_records],
            "note": ("Anomaly = deviation from typical training traffic (Isolation Forest), "
                     "not proof of malice. Contamination controls expected anomaly rate.")}


@router.get("/anomaly/config")
def get_anomaly_config(user: User = Depends(get_current_user)):
    engine.ensure_loaded()
    return {"contamination": engine.contamination,
            "note": "Expected proportion of anomalies; administrators can update it (retrains detector)."}


@router.put("/anomaly/config")
def put_anomaly_config(payload: AnomalyConfigIn, user: User = Depends(require_admin),
                       db: Session = Depends(get_db)):
    result = engine.set_contamination(payload.contamination)
    _record_model_version(db, engine.info)
    log_audit(db, user, "anomaly.config", f"contamination={payload.contamination}")
    db.commit()
    manager.publish("model", "Anomaly detector retrained",
                    {"contamination": payload.contamination})
    return result


# ---------------------------------------------------------------- models
def _record_model_version(db: Session, info: dict) -> None:
    existing = db.query(ModelVersion).filter(ModelVersion.version == info["version"]).first()
    if existing:
        return
    trained_at = None
    try:
        trained_at = datetime.fromisoformat(info["trained_at"])
    except Exception:
        pass
    db.add(ModelVersion(version=info["version"], algorithm=info["algorithm"],
                        metrics=info["metrics"], dataset=info["dataset"],
                        status=info.get("status", "active"), trained_at=trained_at))


@router.get("/models")
def list_models(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    info = engine.model_info()
    _record_model_version(db, info)
    db.commit()
    versions = db.query(ModelVersion).order_by(ModelVersion.created_at.desc()).all()
    return {"items": [{"id": v.id, "version": v.version, "algorithm": v.algorithm,
                       "metrics": v.metrics, "dataset": v.dataset, "status": v.status,
                       "trained_at": iso(v.trained_at)} for v in versions]}


@router.get("/models/current")
def current_model(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    info = engine.model_info()
    _record_model_version(db, info)
    db.commit()
    return info


@router.post("/models/train")
def train_model(user: User = Depends(require_admin), db: Session = Depends(get_db)):
    info = engine.train()
    _record_model_version(db, info)
    log_audit(db, user, "model.train", info["version"])
    db.commit()
    manager.publish("model", "Model retrained on labelled simulated training data",
                    {"version": info["version"], "metrics": info["metrics"]})
    return info


# ---------------------------------------------------------------- reports
@router.get("/reports/academic/{fmt}")
def academic_report(fmt: str, user: User = Depends(get_current_user)):
    if fmt not in ("pdf", "docx"):
        raise HTTPException(status_code=400, detail="Format must be pdf or docx")
    path = settings.report_path / f"CyberGuard_AI_Project_Report.{fmt}"
    if not path.exists():
        raise HTTPException(status_code=404,
                            detail="Academic report not generated yet. Run: python -m app.reports.academic")
    return FileResponse(path, filename=path.name)


@router.get("/reports")
def list_reports(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    reports = db.query(Report).order_by(Report.created_at.desc()).all()
    return {"items": [report_out(r) for r in reports]}


@router.post("/reports")
def create_report(payload: ReportIn, user: User = Depends(require_write),
                  db: Session = Depends(get_db)):
    session = db.get(AnalysisSession, payload.session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Analysis session not found")
    title = payload.title or f"Traffic Analysis Report - {session.filename}"
    summary = session_summary(db, session.id)
    path = generator.build_report(
        payload.format, title,
        {"id": f"session-{session.id}", "dataset": session.filename}, summary,
        filename=generator.safe_filename(title, payload.format))
    report = Report(title=title, format=payload.format, session_id=session.id,
                    file_path=str(path), created_by=user.id)
    db.add(report)
    db.flush()
    log_audit(db, user, "report.create", title)
    db.commit()
    db.refresh(report)
    return report_out(report)


@router.get("/reports/{report_id}/download")
def download_report(report_id: int, user: User = Depends(get_current_user),
                    db: Session = Depends(get_db)):
    report = db.get(Report, report_id)
    if not report or not Path(report.file_path).exists():
        raise HTTPException(status_code=404, detail="Report file not found")
    return FileResponse(report.file_path, filename=Path(report.file_path).name)


# ---------------------------------------------------------------- notifications
@router.get("/notifications")
def list_notifications(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    items = (db.query(Notification)
             .filter(or_(Notification.user_id == user.id, Notification.user_id.is_(None)))
             .order_by(Notification.created_at.desc()).limit(100).all())
    return {"items": [{"id": n.id, "title": n.title, "body": n.body,
                       "is_read": bool(n.is_read), "created_at": iso(n.created_at)}
                      for n in items]}


@router.post("/notifications/{notification_id}/read")
def read_notification(notification_id: int, user: User = Depends(get_current_user),
                      db: Session = Depends(get_db)):
    note = db.get(Notification, notification_id)
    if not note or (note.user_id not in (None, user.id)):
        raise HTTPException(status_code=404, detail="Notification not found")
    note.is_read = True
    db.commit()
    return {"ok": True}


# ---------------------------------------------------------------- admin
@router.get("/admin/users")
def admin_users(user: User = Depends(require_admin), db: Session = Depends(get_db)):
    return {"items": [user_out(u) for u in db.query(User).order_by(User.id).all()]}


@router.patch("/admin/users/{user_id}")
def admin_patch_user(user_id: int, payload: AdminUserPatch,
                     user: User = Depends(require_admin), db: Session = Depends(get_db)):
    target = db.get(User, user_id)
    if not target:
        raise HTTPException(status_code=404, detail="User not found")
    if payload.role is not None:
        role = db.query(Role).filter(Role.name == payload.role).first()
        if not role:
            raise HTTPException(status_code=400,
                                detail="Role must be Administrator, Analyst or Viewer")
        target.role_id = role.id
    if payload.is_active is not None:
        target.is_active = payload.is_active
    log_audit(db, user, "admin.user_update", f"user={target.email}")
    db.commit()
    db.refresh(target)
    return user_out(target)


@router.get("/admin/audit-logs")
def admin_audit_logs(page: int = 1, page_size: int = 50,
                     user: User = Depends(require_admin), db: Session = Depends(get_db)):
    items, total = paginate(db.query(AuditLog).order_by(AuditLog.created_at.desc()),
                            page, page_size)
    return {"items": [{"id": a.id, "user_email": a.user_email, "action": a.action,
                       "detail": a.detail, "created_at": iso(a.created_at)} for a in items],
            "total": total}


@router.get("/admin/stats")
def admin_stats(user: User = Depends(require_admin), db: Session = Depends(get_db)):
    return {"users": db.query(User).count(),
            "sessions": db.query(AnalysisSession).count(),
            "records": db.query(TrafficRecord).count(),
            "bot_predictions": db.query(Prediction).filter(Prediction.label == "BOT").count(),
            "anomalies": db.query(AnomalyResult).filter(AnomalyResult.is_anomaly.is_(True)).count(),
            "events": db.query(SecurityEvent).count(),
            "open_events": db.query(SecurityEvent).filter(SecurityEvent.status == "open").count(),
            "investigations": db.query(Investigation).count(),
            "reports": db.query(Report).count(),
            "model_versions": db.query(ModelVersion).count(),
            "audit_logs": db.query(AuditLog).count()}
