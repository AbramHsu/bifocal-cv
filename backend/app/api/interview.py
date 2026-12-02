"""Interview-preparation endpoint.

Returns the refreshed ``session_detail`` so the frontend renders the advice
from the same response shape as every other stage.
"""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_llm, get_session_or_404
from app.core.db import get_db
from app.models.entities import SessionRecord
from app.services.interview import run_interview_prep
from app.services.session_store import session_detail

router = APIRouter(prefix="/api/sessions", tags=["interview"])


@router.post("/{session_id}/interview-prep")
def interview_prep_session(
    session: SessionRecord = Depends(get_session_or_404),
    db: Session = Depends(get_db),
    llm=Depends(get_llm),
) -> dict:
    run_interview_prep(db, session, llm)
    return session_detail(db, session)
