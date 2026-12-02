"""Analysis-stage endpoints.

Only the report read lands in this task; match analysis itself is added with
the match service. A report is valid only for the session's current input
revision: once any input changes, older reports are stale and the frontend is
told to re-run the analysis rather than being shown outdated results.
"""

from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from app.api.deps import get_session_or_404
from app.core.db import get_db
from app.models.entities import MatchReportRecord, SessionRecord

router = APIRouter(prefix="/api/sessions", tags=["analyze"])

STALE_REPORT = {"error": {"code": "stale", "message": "请先重新分析"}}


@router.get("/{session_id}/report")
def read_report(
    session: SessionRecord = Depends(get_session_or_404),
    db: Session = Depends(get_db),
):
    report = (
        db.query(MatchReportRecord)
        .filter(
            MatchReportRecord.session_id == session.id,
            MatchReportRecord.input_revision == session.input_revision,
        )
        .order_by(MatchReportRecord.created_at.desc(), MatchReportRecord.id.desc())
        .first()
    )
    if report is None:
        return JSONResponse(status_code=409, content=STALE_REPORT)
    return report.json or {}
