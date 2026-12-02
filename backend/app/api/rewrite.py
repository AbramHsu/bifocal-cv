"""Supplement, rewrite, and inline-edit endpoints.

All three return the refreshed ``session_detail`` so the frontend can render the
new state from one response. Supplements replace the current round rather than
appending; rewrite creates a new version; patching a field drops the stale
fact-check result.
"""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_llm, get_session_or_404
from app.core.db import get_db
from app.models.entities import SessionRecord
from app.schemas.pipeline import OptimizedPatch, SupplementsPayload
from app.services.rewrite import (
    apply_optimized_patch,
    run_rewrite,
    save_supplements,
)
from app.services.session_store import session_detail

router = APIRouter(prefix="/api/sessions", tags=["rewrite"])


@router.post("/{session_id}/supplements")
def save_supplement_answers(
    payload: SupplementsPayload,
    session: SessionRecord = Depends(get_session_or_404),
    db: Session = Depends(get_db),
) -> dict:
    save_supplements(db, session, payload.items)
    return session_detail(db, session)


@router.post("/{session_id}/rewrite")
def rewrite_session(
    session: SessionRecord = Depends(get_session_or_404),
    db: Session = Depends(get_db),
    llm=Depends(get_llm),
) -> dict:
    run_rewrite(db, session, llm)
    return session_detail(db, session)


@router.patch("/{session_id}/optimized")
def patch_optimized(
    payload: OptimizedPatch,
    session: SessionRecord = Depends(get_session_or_404),
    db: Session = Depends(get_db),
) -> dict:
    apply_optimized_patch(db, session, payload.path, payload.value)
    return session_detail(db, session)
