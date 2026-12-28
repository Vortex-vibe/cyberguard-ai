"""AI assistant + knowledge-base endpoints (Viewer may chat)."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.database.session import get_db
from app.models.models import AnalysisSession, Investigation, User
from app.core.config import settings
from app.rag import assistant as rag_assistant
from app.rag.assistant import answer_question
from app.rag.knowledge import ARTICLES, get_article
from app.schemas.schemas import ChatIn
from app.services.analysis import session_summary
from app.services.common import log_audit

router = APIRouter(tags=["assistant"])


def _context(db: Session, session_id: int | None, investigation_id: int | None) -> str:
    parts = []
    if session_id:
        session = db.get(AnalysisSession, session_id)
        if session:
            s = session_summary(db, session.id)
            parts.append(
                f"Analysis session {session.id} ({session.filename}): "
                f"{s['total']} flows, {s['benign']} BENIGN, {s['bot']} BOT, "
                f"{s['anomalies']} anomalies, risk distribution {s['risk_distribution']}.")
    if investigation_id:
        inv = db.get(Investigation, investigation_id)
        if inv:
            parts.append(
                f"Investigation {inv.id} '{inv.title}': severity {inv.severity}, "
                f"status {inv.status}. Description: {inv.description or '(none)'} "
                f"Recommendations: {inv.recommendations or '(none recorded)'}")
    return "\n".join(parts)


@router.post("/assistant/chat")
def chat(payload: ChatIn, user: User = Depends(get_current_user),
         db: Session = Depends(get_db)):
    context = _context(db, payload.session_id, payload.investigation_id)
    result = answer_question(payload.message, context=context,
                             history=[h.model_dump() for h in payload.history])
    log_audit(db, user, "assistant.chat", f"engine={result['engine']}")
    db.commit()
    return result


@router.get("/assistant/status")
def assistant_status(user: User = Depends(get_current_user)):
    """Diagnostics: whether Gemini is configured and the last error (no secrets)."""
    return {"gemini_configured": bool(settings.gemini_api_key),
            "model": settings.gemini_model,
            "last_error": rag_assistant.LAST_GEMINI_ERROR}


@router.get("/knowledge/articles")
def list_articles(search: str = "", category: str = "",
                  user: User = Depends(get_current_user)):
    items = []
    for a in ARTICLES:
        if category and a["category"].lower() != category.lower():
            continue
        if search and search.lower() not in (a["title"] + a["summary"] + a["body"]).lower():
            continue
        items.append({"slug": a["slug"], "title": a["title"], "category": a["category"],
                      "summary": a["summary"], "references": a["references"]})
    return {"items": items}


@router.get("/knowledge/articles/{slug}")
def get_one_article(slug: str, user: User = Depends(get_current_user)):
    article = get_article(slug)
    if not article:
        raise HTTPException(status_code=404, detail="Article not found")
    return article
