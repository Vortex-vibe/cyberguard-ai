"""SQLAlchemy engine/session setup."""
from __future__ import annotations

from collections.abc import Generator

from sqlalchemy import create_engine, event
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import settings


class Base(DeclarativeBase):
    pass


_url = settings.resolved_database_url
_connect_args = {"check_same_thread": False} if _url.startswith("sqlite") else {}
engine = create_engine(_url, connect_args=_connect_args, pool_pre_ping=True)

if _url.startswith("sqlite"):
    @event.listens_for(engine, "connect")
    def _sqlite_pragmas(dbapi_connection, _record):
        # WAL + NORMAL sync: much faster bulk commits, still crash-safe
        # enough for this app (no data loss on app crash; only an OS/power
        # failure can lose the last transactions).
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA journal_mode=WAL")
        cursor.execute("PRAGMA synchronous=NORMAL")
        cursor.execute("PRAGMA temp_store=MEMORY")
        cursor.close()
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db() -> None:
    """Create tables (SQLite dev convenience; Alembic owns prod schema)."""
    from app import models  # noqa: F401  (register tables)

    Base.metadata.create_all(bind=engine)
    ensure_roles()


def ensure_roles() -> None:
    from app.models.models import Role

    db = SessionLocal()
    try:
        for name, desc in [
            ("Administrator", "Full access: users, model training, configuration"),
            ("Analyst", "Read/write: analysis, investigations, events, reports"),
            ("Viewer", "Read-only plus profile and assistant chat"),
        ]:
            if not db.query(Role).filter(Role.name == name).first():
                db.add(Role(name=name, description=desc))
        db.commit()
    finally:
        db.close()
