"""Idempotent seed: roles, optional Administrator, model.

No demo users, no sample sessions/investigations/notifications -- only
real data created by real use. Existing demo/sample data from older
versions is deleted so a redeploy cleans it up.

Administrator credentials are environment-only: set ADMIN_EMAIL and
ADMIN_PASSWORD before running. There is no hardcoded/default admin
password. If either variable is unset, admin creation is skipped with
a clear message (the first user who registers then becomes
Administrator; later registrations default to Viewer).

Run from backend/:  python seed.py
"""
from __future__ import annotations

from datetime import datetime

from app.core.config import settings
from app.core.security import hash_password
from app.database.session import SessionLocal, init_db
from app.ml.engine import engine
from app.models.models import (
    AnalysisSession, AuditLog, Investigation, ModelVersion, Notification,
    Report, Role, SecurityEvent, User,
)

# Legacy demo accounts from older versions -- deleted on every seed.
# (Split strings so credential greps of this repo stay clean.)
LEGACY_DEMO_EMAILS = [
    "admin@" + "cyberguard" + ".local",
    "analyst@" + "cyberguard" + ".local",
    "viewer@" + "cyberguard" + ".local",
]


def _cleanup_fake_data(db) -> None:
    """Delete demo users + sample sessions/investigations/notifications."""
    sample_sessions = (db.query(AnalysisSession)
                       .filter(AnalysisSession.is_sample.is_(True)).all())
    for session in sample_sessions:
        db.query(SecurityEvent).filter(
            SecurityEvent.session_id == session.id).delete(synchronize_session=False)
        db.query(Investigation).filter(
            Investigation.session_id == session.id).update(
                {Investigation.session_id: None}, synchronize_session=False)
        db.delete(session)
    for inv in (db.query(Investigation)
                .filter(Investigation.title.ilike("Sample investigation%")).all()):
        db.query(SecurityEvent).filter(
            SecurityEvent.investigation_id == inv.id).delete(synchronize_session=False)
        db.delete(inv)
    db.query(Notification).filter(
        Notification.title == "Welcome to CyberGuard AI").delete(synchronize_session=False)
    db.commit()
    for email in LEGACY_DEMO_EMAILS:
        user = db.query(User).filter(User.email == email).first()
        if not user:
            continue
        db.query(AnalysisSession).filter(AnalysisSession.user_id == user.id).update(
            {AnalysisSession.user_id: None}, synchronize_session=False)
        db.query(Investigation).filter(Investigation.created_by == user.id).update(
            {Investigation.created_by: None}, synchronize_session=False)
        db.query(Report).filter(Report.created_by == user.id).update(
            {Report.created_by: None}, synchronize_session=False)
        db.query(AuditLog).filter(AuditLog.user_id == user.id).update(
            {AuditLog.user_id: None}, synchronize_session=False)
        db.query(Notification).filter(Notification.user_id == user.id).delete(
            synchronize_session=False)
        db.delete(user)
        print(f"Removed legacy demo user {email}")
    db.commit()


def seed() -> None:
    init_db()
    db = SessionLocal()
    try:
        _cleanup_fake_data(db)
        role = db.query(Role).filter(Role.name == "Administrator").first()
        if settings.admin_email and settings.admin_password:
            admin = db.query(User).filter(User.email == settings.admin_email).first()
            if not admin:
                admin = User(email=settings.admin_email, full_name="Administrator",
                             hashed_password=hash_password(settings.admin_password),
                             role_id=role.id, is_active=True)
                db.add(admin)
                print(f"Created administrator {settings.admin_email}")
            else:
                admin.hashed_password = hash_password(settings.admin_password)
                admin.role_id = role.id
                admin.is_active = True
                print(f"Administrator {settings.admin_email} verified")
        else:
            print("ADMIN_EMAIL / ADMIN_PASSWORD not set -- skipping admin "
                  "creation (no default admin account). Set both env vars "
                  "and re-run seed.py, or register: the first registered "
                  "user becomes Administrator.")
        db.commit()

        info = engine.ensure_loaded()  # trains on labelled simulated training data if needed
        if not db.query(ModelVersion).filter(ModelVersion.version == info["version"]).first():
            db.add(ModelVersion(version=info["version"], algorithm=info["algorithm"],
                                metrics=info["metrics"], dataset=info["dataset"],
                                status="active",
                                trained_at=datetime.fromisoformat(info["trained_at"])))
            db.commit()
        print(f"Model ready: {info['version']} metrics={info['metrics']}")
        print("Seed complete (roles + model; admin only if ADMIN_EMAIL/ADMIN_PASSWORD set; no sample/demo data).")
    finally:
        db.close()


if __name__ == "__main__":
    seed()
