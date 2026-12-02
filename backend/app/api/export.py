"""Export endpoint and the server-side fact-check gate.

Task 12 only gates the request: the real DOCX body arrives in Task 13. The gate
lives on the server so a client that skips the UI still cannot export unchecked
or unacknowledged text.
"""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import get_session_or_404
from app.core.db import get_db
from app.core.errors import AppError
from app.models.entities import SessionRecord
from app.services.factcheck import ensure_exportable

router = APIRouter(prefix="/api/sessions", tags=["export"])

SUPPORTED_FORMATS = frozenset({"docx"})
UNSUPPORTED_FORMAT = "暂不支持该导出格式，请使用 docx。"


@router.get("/{session_id}/export")
def export_session(
    session: SessionRecord = Depends(get_session_or_404),
    db: Session = Depends(get_db),
    format: str = Query(default="docx"),
) -> dict:
    if format not in SUPPORTED_FORMATS:
        raise AppError(
            code="unsupported_format", message=UNSUPPORTED_FORMAT, status=400
        )
    ensure_exportable(db, session)
    # Task 13 replaces this body with the real DOCX file.
    return {"ok": True}
