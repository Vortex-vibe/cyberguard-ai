"""Traffic analysis endpoints (upload, sessions, records, predict, export)."""
from __future__ import annotations

import asyncio
import csv
import io
import os
import tempfile

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile
from fastapi.responses import Response
from sqlalchemy import or_
from sqlalchemy.orm import Session, joinedload

from app.api.deps import get_current_user, require_write
from app.database.session import get_db
from app.database.session import SessionLocal
from app.ml.dataset import FEATURES
from app.ml.engine import engine
from app.models.models import AnalysisSession, Prediction, TrafficRecord, User
from app.schemas.schemas import PredictIn
from app.services.analysis import analyse_csv_file, session_summary
from app.websocket.manager import manager
from app.services.common import log_audit, paginate, record_out, session_out

router = APIRouter(prefix="/analysis", tags=["analysis"])


@router.post("/upload")
async def upload(file: UploadFile = File(...), user: User = Depends(require_write),
                 db: Session = Depends(get_db)):
    """No file-size or row limit: stream to disk, analyse in chunks,
    publish real-time progress over the websocket."""
    if not (file.filename or "").lower().endswith(".csv"):
        raise HTTPException(status_code=400, detail="Only .csv files are accepted")
    manager.set_loop(asyncio.get_running_loop())
    fd, tmp_path = tempfile.mkstemp(suffix=".csv", prefix="cyberguard-upload-")
    size = 0
    try:
        with os.fdopen(fd, "wb") as out:
            while True:
                chunk = await file.read(1024 * 1024)
                if not chunk:
                    break
                size += len(chunk)
                out.write(chunk)
        if size == 0:
            raise HTTPException(status_code=400, detail="Uploaded file is empty")

        def work():
            worker_db = SessionLocal()
            try:
                from app.models.models import User as UserModel
                worker_user = worker_db.get(UserModel, user.id)
                session = analyse_csv_file(worker_db, worker_user, file.filename, tmp_path)
                return session.id
            finally:
                worker_db.close()

        try:
            session_id = await asyncio.get_running_loop().run_in_executor(None, work)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc))
    finally:
        try:
            os.unlink(tmp_path)
        except OSError:
            pass
    session = db.get(AnalysisSession, session_id)
    log_audit(db, user, "analysis.upload", f"{file.filename} rows={session.row_count} bytes={size}")
    db.commit()
    return session_out(session, summary=session_summary(db, session.id))

@router.get("/sessions")
def list_sessions(search: str = "", page: int = 1, page_size: int = 20,
                  user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    query = db.query(AnalysisSession).order_by(AnalysisSession.created_at.desc())
    if search:
        query = query.filter(AnalysisSession.filename.ilike(f"%{search}%"))
    items, total = paginate(query, page, page_size)
    return {"items": [session_out(s, summary=session_summary(db, s.id)) for s in items],
            "total": total, "page": page, "page_size": page_size}


@router.get("/sessions/{session_id}")
def get_session(session_id: int, user: User = Depends(get_current_user),
                db: Session = Depends(get_db)):
    session = db.get(AnalysisSession, session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Analysis session not found")
    return session_out(session, summary=session_summary(db, session.id))


@router.get("/sessions/{session_id}/records")
def list_records(session_id: int, search: str = "", label: str = "",
                 anomaly: bool | None = None, sort: str = "row_index",
                 page: int = 1, page_size: int = 20,
                 user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if not db.get(AnalysisSession, session_id):
        raise HTTPException(status_code=404, detail="Analysis session not found")
    query = (db.query(TrafficRecord)
             .options(joinedload(TrafficRecord.prediction), joinedload(TrafficRecord.anomaly))
             .join(Prediction, Prediction.record_id == TrafficRecord.id)
             .filter(TrafficRecord.session_id == session_id))
    if label:
        query = query.filter(Prediction.label == label.upper())
    if anomaly is not None:
        from app.models.models import AnomalyResult
        query = query.join(AnomalyResult, AnomalyResult.record_id == TrafficRecord.id) \
                     .filter(AnomalyResult.is_anomaly.is_(anomaly))
    if search:
        query = query.filter(or_(Prediction.label.ilike(f"%{search}%"),
                                 Prediction.risk_level.ilike(f"%{search}%")))
    sort_map = {"row_index": TrafficRecord.row_index, "-row_index": TrafficRecord.row_index.desc(),
                "risk_score": Prediction.risk_score, "-risk_score": Prediction.risk_score.desc(),
                "confidence": Prediction.confidence, "-confidence": Prediction.confidence.desc()}
    query = query.order_by(sort_map.get(sort, TrafficRecord.row_index))
    items, total = paginate(query, page, page_size)
    return {"items": [record_out(r) for r in items], "total": total,
            "page": page, "page_size": page_size}


@router.get("/sessions/{session_id}/export.csv")
def export_csv(session_id: int, user: User = Depends(get_current_user),
               db: Session = Depends(get_db)):
    session = db.get(AnalysisSession, session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Analysis session not found")
    records = (db.query(TrafficRecord)
               .options(joinedload(TrafficRecord.prediction), joinedload(TrafficRecord.anomaly))
               .filter(TrafficRecord.session_id == session_id)
               .order_by(TrafficRecord.row_index).all())
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(["row_index", *FEATURES, "predicted_label", "confidence",
                     "is_anomaly", "anomaly_score", "rules", "risk_score", "risk_level"])
    for r in records:
        p, a = r.prediction, r.anomaly
        writer.writerow([r.row_index, *[r.features.get(f, 0) for f in FEATURES],
                         p.label if p else "", p.confidence if p else "",
                         bool(a.is_anomaly) if a else "", a.score if a else "",
                         ";".join(rule["rule"] for rule in (p.rules or [])) if p else "",
                         p.risk_score if p else "", p.risk_level if p else ""])
    return Response(content=buffer.getvalue(), media_type="text/csv",
                    headers={"Content-Disposition":
                             f'attachment; filename="session_{session_id}_export.csv"'})


@router.post("/predict")
def predict(payload: PredictIn, user: User = Depends(get_current_user)):
    features, issues = {}, []
    for feature in FEATURES:
        value = payload.features.get(feature, 0)
        try:
            features[feature] = float(value)
        except (TypeError, ValueError):
            features[feature] = 0.0
            issues.append(f"non-numeric value in {feature}: {value!r}")
        if features[feature] < 0:
            issues.append(f"negative value in {feature}: {features[feature]}")
    result = engine.predict_rows([features], [issues])[0]
    return {"id": None, "session_id": None, "row_index": 0, "features": features,
            "data_quality_issues": issues, **result}


