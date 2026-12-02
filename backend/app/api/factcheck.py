"""Fact-check and acknowledgment endpoints.

Both return the refreshed ``session_detail`` (204 for the acknowledgment) so the
frontend renders from one response. The export gate itself lives in
``app.api.export`` and is enforced server-side.
"""

from fastapi import APIRouter, Depends, Response
from sqlalchemy.orm import Session

from app.api.deps import get_llm, get_session_or_404
from app.core.db import get_db
from app.models.entities import SessionRecord
from app.services.factcheck import acknowledge_unsupported, run_fact_check
from app.services.session_store import session_detail

router = APIRouter(prefix="/api/sessions", tags=["factcheck"])


@router.post("/{session_id}/fact-check")
def fact_check_session(
    session: SessionRecord = Depends(get_session_or_404),
    db: Session = Depends(get_db),
    llm=Depends(get_llm),
) -> dict:
    run_fact_check(db, session, llm)
    return session_detail(db, session)


@router.post("/{session_id}/fact-check/acknowledge", status_code=204)
def acknowledge_session(
    session: SessionRecord = Depends(get_session_or_404),
    db: Session = Depends(get_db),
) -> Response:
    acknowledge_unsupported(db, session)
    return Response(status_code=204)
