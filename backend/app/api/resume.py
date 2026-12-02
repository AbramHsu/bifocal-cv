from fastapi import APIRouter, Depends, File, Request, UploadFile
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.api.deps import get_llm, get_session_or_404
from app.core.db import get_db
from app.models.entities import SessionRecord
from app.services.resume import save_resume_text, save_resume_upload
from app.services.session_store import session_detail

router = APIRouter(prefix="/api/sessions", tags=["resume"])


class ResumeTextIn(BaseModel):
    text: str = ""


@router.post("/{session_id}/resume")
def upload_resume(
    request: Request,
    file: UploadFile = File(...),
    session: SessionRecord = Depends(get_session_or_404),
    db: Session = Depends(get_db),
    llm=Depends(get_llm),
) -> dict:
    save_resume_upload(
        db, session, file, llm, settings=request.app.state.settings
    )
    return session_detail(db, session)


@router.post("/{session_id}/resume-text")
def paste_resume(
    request: Request,
    payload: ResumeTextIn | None = None,
    session: SessionRecord = Depends(get_session_or_404),
    db: Session = Depends(get_db),
    llm=Depends(get_llm),
) -> dict:
    save_resume_text(
        db,
        session,
        payload.text if payload else "",
        llm,
        settings=request.app.state.settings,
    )
    return session_detail(db, session)
