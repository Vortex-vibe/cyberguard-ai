"""SQLAlchemy models for CyberGuard AI."""
from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import JSON, Boolean, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.session import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class Role(Base, TimestampMixin):
    __tablename__ = "roles"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(50), unique=True, index=True)
    description: Mapped[str | None] = mapped_column(String(255))
    users = relationship("User", back_populates="role")


class User(Base, TimestampMixin):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    full_name: Mapped[str] = mapped_column(String(255), default="")
    hashed_password: Mapped[str] = mapped_column(String(512))
    role_id: Mapped[int] = mapped_column(ForeignKey("roles.id"), index=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    role = relationship("Role", back_populates="users", lazy="joined")

    @property
    def role_name(self) -> str:
        return self.role.name if self.role else "Viewer"


class AnalysisSession(Base, TimestampMixin):
    __tablename__ = "analysis_sessions"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), index=True, nullable=True)
    filename: Mapped[str] = mapped_column(String(512))
    row_count: Mapped[int] = mapped_column(Integer, default=0)
    columns: Mapped[list] = mapped_column(JSON, default=list)
    preview: Mapped[list] = mapped_column(JSON, default=list)
    status: Mapped[str] = mapped_column(String(50), default="completed", index=True)
    message: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_sample: Mapped[bool] = mapped_column(Boolean, default=False)
    records = relationship("TrafficRecord", back_populates="session", cascade="all, delete-orphan")


class TrafficRecord(Base, TimestampMixin):
    __tablename__ = "traffic_records"
    id: Mapped[int] = mapped_column(primary_key=True)
    session_id: Mapped[int] = mapped_column(ForeignKey("analysis_sessions.id"), index=True)
    row_index: Mapped[int] = mapped_column(Integer, default=0)
    features: Mapped[dict] = mapped_column(JSON, default=dict)
    data_quality_issues: Mapped[list] = mapped_column(JSON, default=list)
    session = relationship("AnalysisSession", back_populates="records")
    prediction = relationship("Prediction", back_populates="record", uselist=False, cascade="all, delete-orphan")
    anomaly = relationship("AnomalyResult", back_populates="record", uselist=False, cascade="all, delete-orphan")


class Prediction(Base, TimestampMixin):
    __tablename__ = "predictions"
    id: Mapped[int] = mapped_column(primary_key=True)
    record_id: Mapped[int] = mapped_column(ForeignKey("traffic_records.id"), unique=True, index=True)
    label: Mapped[str] = mapped_column(String(50), index=True)
    confidence: Mapped[float] = mapped_column(Float, default=0.0)
    engine: Mapped[str] = mapped_column(String(100), default="random-forest")
    rules: Mapped[list] = mapped_column(JSON, default=list)
    risk_score: Mapped[float] = mapped_column(Float, default=0.0, index=True)
    risk_level: Mapped[str] = mapped_column(String(20), default="low", index=True)
    risk_factors: Mapped[list] = mapped_column(JSON, default=list)
    record = relationship("TrafficRecord", back_populates="prediction")


class AnomalyResult(Base, TimestampMixin):
    __tablename__ = "anomaly_results"
    id: Mapped[int] = mapped_column(primary_key=True)
    record_id: Mapped[int] = mapped_column(ForeignKey("traffic_records.id"), unique=True, index=True)
    is_anomaly: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    score: Mapped[float] = mapped_column(Float, default=0.0)
    engine: Mapped[str] = mapped_column(String(100), default="isolation-forest")
    explanation: Mapped[str] = mapped_column(Text, default="")
    record = relationship("TrafficRecord", back_populates="anomaly")


class Investigation(Base, TimestampMixin):
    __tablename__ = "investigations"
    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(512), index=True)
    description: Mapped[str] = mapped_column(Text, default="")
    severity: Mapped[str] = mapped_column(String(20), default="medium", index=True)
    status: Mapped[str] = mapped_column(String(50), default="open", index=True)
    recommendations: Mapped[str] = mapped_column(Text, default="")
    session_id: Mapped[int | None] = mapped_column(ForeignKey("analysis_sessions.id"), nullable=True, index=True)
    created_by: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    notes = relationship("InvestigationNote", back_populates="investigation", cascade="all, delete-orphan")
    session = relationship("AnalysisSession")


class InvestigationNote(Base, TimestampMixin):
    __tablename__ = "investigation_notes"
    id: Mapped[int] = mapped_column(primary_key=True)
    investigation_id: Mapped[int] = mapped_column(ForeignKey("investigations.id"), index=True)
    author_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    author_email: Mapped[str] = mapped_column(String(255), default="")
    body: Mapped[str] = mapped_column(Text)
    investigation = relationship("Investigation", back_populates="notes")


class SecurityEvent(Base, TimestampMixin):
    __tablename__ = "security_events"
    id: Mapped[int] = mapped_column(primary_key=True)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)
    event_type: Mapped[str] = mapped_column(String(100), index=True)
    source: Mapped[str] = mapped_column(String(255), default="analysis-engine")
    severity: Mapped[str] = mapped_column(String(20), default="medium", index=True)
    status: Mapped[str] = mapped_column(String(50), default="open", index=True)
    session_id: Mapped[int | None] = mapped_column(ForeignKey("analysis_sessions.id"), nullable=True, index=True)
    record_id: Mapped[int | None] = mapped_column(ForeignKey("traffic_records.id"), nullable=True)
    investigation_id: Mapped[int | None] = mapped_column(ForeignKey("investigations.id"), nullable=True, index=True)
    detail: Mapped[str] = mapped_column(Text, default="")


class Notification(Base, TimestampMixin):
    __tablename__ = "notifications"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True, index=True)
    title: Mapped[str] = mapped_column(String(512))
    body: Mapped[str] = mapped_column(Text, default="")
    is_read: Mapped[bool] = mapped_column(Boolean, default=False, index=True)


class Report(Base, TimestampMixin):
    __tablename__ = "reports"
    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(512))
    format: Mapped[str] = mapped_column(String(10), index=True)
    session_id: Mapped[int | None] = mapped_column(ForeignKey("analysis_sessions.id"), nullable=True, index=True)
    investigation_id: Mapped[int | None] = mapped_column(ForeignKey("investigations.id"), nullable=True)
    file_path: Mapped[str] = mapped_column(String(1024))
    created_by: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)


class ModelVersion(Base, TimestampMixin):
    __tablename__ = "model_versions"
    id: Mapped[int] = mapped_column(primary_key=True)
    version: Mapped[str] = mapped_column(String(100), unique=True, index=True)
    algorithm: Mapped[str] = mapped_column(String(255), default="RandomForestClassifier")
    metrics: Mapped[dict] = mapped_column(JSON, default=dict)
    dataset: Mapped[str] = mapped_column(Text, default="")
    status: Mapped[str] = mapped_column(String(50), default="active", index=True)
    trained_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class AuditLog(Base, TimestampMixin):
    __tablename__ = "audit_logs"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True, index=True)
    user_email: Mapped[str] = mapped_column(String(255), default="")
    action: Mapped[str] = mapped_column(String(255), index=True)
    detail: Mapped[str] = mapped_column(Text, default="")


class LiveTraffic(Base, TimestampMixin):
    """One real HTTP request that hit this server, analysed live."""
    __tablename__ = "live_traffic"
    id: Mapped[int] = mapped_column(primary_key=True)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)
    method: Mapped[str] = mapped_column(String(10), index=True)
    path: Mapped[str] = mapped_column(String(1024), index=True)
    status_code: Mapped[int] = mapped_column(Integer, index=True)
    duration_ms: Mapped[float] = mapped_column(Float, default=0.0)
    response_bytes: Mapped[int] = mapped_column(Integer, default=0)
    request_bytes: Mapped[int] = mapped_column(Integer, default=0)
    ip_hash: Mapped[str] = mapped_column(String(32), index=True, default="")
    ip_truncated: Mapped[str] = mapped_column(String(64), default="")
    user_agent_family: Mapped[str] = mapped_column(String(80), default="unknown")
    requests_last_60s: Mapped[int] = mapped_column(Integer, default=1)
    error_rate_60s: Mapped[float] = mapped_column(Float, default=0.0)
    rules: Mapped[list] = mapped_column(JSON, default=list)
    risk_score: Mapped[float] = mapped_column(Float, default=0.0, index=True)
    risk_level: Mapped[str] = mapped_column(String(20), default="low", index=True)
    risk_factors: Mapped[list] = mapped_column(JSON, default=list)
    is_anomaly: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
