"""Export endpoint and the server-side fact-check gate.

The gate lives on the server so a client that skips the UI still cannot export
unchecked or unacknowledged text. Only after :func:`ensure_exportable` passes is
the latest optimized resume rendered to a temporary DOCX that is deleted once
the download response has been sent.
"""

from __future__ import annotations

import tempfile
from pathlib import Path
from urllib.parse import quote

from fastapi import APIRouter, Depends, Query
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from starlette.background import BackgroundTask

from app.api.deps import get_session_or_404
from app.core.db import get_db
from app.core.errors import AppError
from app.export.docx_export import render_docx
from app.export.naming import export_filename
from app.models.entities import (
    JdAnalysisRecord,
    OptimizedResumeRecord,
    SessionRecord,
)
from app.services.factcheck import ensure_exportable

router = APIRouter(prefix="/api/sessions", tags=["export"])

SUPPORTED_FORMATS = frozenset({"docx"})
UNSUPPORTED_FORMAT = "暂不支持该导出格式，请使用 docx。"
MISSING_OPTIMIZED = "请先完成改写，再导出简历。"
DEFAULT_TITLE = "简历"

DOCX_MEDIA_TYPE = (
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
)


def _latest_optimized(db: Session, session: SessionRecord) -> OptimizedResumeRecord | None:
    """The exact version the UI shows: current revision, highest version."""
    return (
        db.query(OptimizedResumeRecord)
        .filter(
            OptimizedResumeRecord.session_id == session.id,
            OptimizedResumeRecord.input_revision == session.input_revision,
        )
        .order_by(
            OptimizedResumeRecord.version.desc(),
            OptimizedResumeRecord.created_at.desc(),
            OptimizedResumeRecord.id.desc(),
        )
        .first()
    )


def _jd_title(db: Session, session: SessionRecord) -> str:
    record = (
        db.query(JdAnalysisRecord)
        .filter(JdAnalysisRecord.session_id == session.id)
        .order_by(JdAnalysisRecord.created_at.desc(), JdAnalysisRecord.id.desc())
        .first()
    )
    payload = (record.analyzed_json if record is not None else None) or {}
    title = payload.get("title") if isinstance(payload, dict) else None
    return title.strip() if isinstance(title, str) else ""


def _remove_file(path: Path) -> None:
    try:
        path.unlink(missing_ok=True)
    except OSError:
        # A leftover temp file must never turn a finished download into an error.
        pass


@router.get("/{session_id}/export")
def export_session(
    session: SessionRecord = Depends(get_session_or_404),
    db: Session = Depends(get_db),
    format: str = Query(default="docx"),
):
    if format not in SUPPORTED_FORMATS:
        raise AppError(
            code="unsupported_format", message=UNSUPPORTED_FORMAT, status=400
        )
    # The gate runs before any file is produced; ExportBlocked renders as 409.
    ensure_exportable(db, session)

    optimized = _latest_optimized(db, session)
    if optimized is None:
        raise AppError(code="missing_input", message=MISSING_OPTIMIZED, status=409)
    payload = optimized.json or {}
    resume = payload.get("resume") if isinstance(payload, dict) else None
    resume = resume if isinstance(resume, dict) else {}

    # delete=False because FileResponse streams after this function returns and
    # the background task owns cleanup; close immediately so Windows unlocks it.
    temp = tempfile.NamedTemporaryFile(  # noqa: SIM115
        delete=False, suffix=".docx"
    )
    temp.close()
    out_path = Path(temp.name)
    try:
        render_docx(resume, out_path)
    except Exception:
        _remove_file(out_path)
        raise

    basics = resume.get("basics")
    name = basics.get("name") if isinstance(basics, dict) else ""
    filename = export_filename(name, _jd_title(db, session) or DEFAULT_TITLE, "docx")
    headers = {
        "Content-Disposition": (
            f"attachment; filename*=UTF-8''{quote(filename, safe='')}"
        )
    }
    return FileResponse(
        out_path,
        media_type=DOCX_MEDIA_TYPE,
        headers=headers,
        background=BackgroundTask(_remove_file, out_path),
    )
