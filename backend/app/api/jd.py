from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.api.deps import get_llm, get_session_or_404
from app.core.db import get_db
from app.models.entities import SessionRecord
from app.schemas.jd import JdAnalysis
from app.services.jd import save_context, save_jd, update_jd
from app.services.session_store import session_detail

router = APIRouter(prefix="/api/sessions", tags=["jd"])


class JdTextIn(BaseModel):
    text: str = ""


class ContextIn(BaseModel):
    text: str = ""


@router.post("/{session_id}/jd")
def analyze_jd_endpoint(
    payload: JdTextIn | None = None,
    session: SessionRecord = Depends(get_session_or_404),
    db: Session = Depends(get_db),
    llm=Depends(get_llm),
) -> dict:
    save_jd(db, session, payload.text if payload else "", llm)
    return session_detail(db, session)


@router.put("/{session_id}/jd")
def edit_jd_endpoint(
    payload: JdAnalysis,
    session: SessionRecord = Depends(get_session_or_404),
    db: Session = Depends(get_db),
) -> dict:
    update_jd(db, session, payload)
    return session_detail(db, session)


@router.post("/{session_id}/context")
def save_context_endpoint(
    payload: ContextIn | None = None,
    session: SessionRecord = Depends(get_session_or_404),
    db: Session = Depends(get_db),
) -> dict:
    save_context(db, session, payload.text if payload else "")
    return session_detail(db, session)
