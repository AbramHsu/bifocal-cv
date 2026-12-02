"""Export endpoints and the server-side fact-check gate.

The gate lives on the server so a client that skips the UI still cannot export
unchecked or unacknowledged text. Only after :func:`ensure_exportable` passes is
the latest optimized resume rendered to a temporary DOCX or PDF that is deleted
once the download response has been sent.

``GET /resume/print`` returns the same content as a print-friendly HTML page for
preview; see the exemption comment on that route.
"""

from __future__ import annotations

import tempfile
from pathlib import Path
from urllib.parse import quote

from fastapi import APIRouter, Depends, Query
from fastapi.responses import FileResponse, HTMLResponse
from sqlalchemy.orm import Session
from starlette.background import BackgroundTask

from app.api.deps import get_session_or_404
from app.core.db import get_db
from app.core.errors import AppError
from app.export.docx_export import render_docx
from app.export.html_export import render_resume_html
from app.export.naming import export_filename
from app.export.pdf_export import render_pdf
from app.models.entities import (
    JdAnalysisRecord,
    OptimizedResumeRecord,
    SessionRecord,
)
from app.services.factcheck import ensure_exportable

router = APIRouter(prefix="/api/sessions", tags=["export"])

SUPPORTED_FORMATS = frozenset({"docx", "pdf"})
UNSUPPORTED_FORMAT = "暂不支持该导出格式，请使用 docx 或 pdf。"
MISSING_OPTIMIZED = "请先完成改写，再导出简历。"
DEFAULT_TITLE = "简历"

DOCX_MEDIA_TYPE = (
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
)
PDF_MEDIA_TYPE = "application/pdf"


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


def _latest_resume(db: Session, session: SessionRecord) -> dict:
    optimized = _latest_optimized(db, session)
    if optimized is None:
        raise AppError(code="missing_input", message=MISSING_OPTIMIZED, status=409)
    payload = optimized.json or {}
    resume = payload.get("resume") if isinstance(payload, dict) else None
    return resume if isinstance(resume, dict) else {}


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
    # It applies to every downloadable format, PDF included.
    ensure_exportable(db, session)

    resume = _latest_resume(db, session)

    # delete=False because FileResponse streams after this function returns and
    # the background task owns cleanup; close immediately so Windows unlocks it.
    temp = tempfile.NamedTemporaryFile(  # noqa: SIM115
        delete=False, suffix=f".{format}"
    )
    temp.close()
    out_path = Path(temp.name)
    try:
        if format == "pdf":
            render_pdf(resume, out_path)
            media_type = PDF_MEDIA_TYPE
        else:
            render_docx(resume, out_path)
            media_type = DOCX_MEDIA_TYPE
    except Exception:
        # Includes pdf_unavailable: the AppError handler turns it into a 503 so
        # the client can offer the print page instead; no partial file remains.
        _remove_file(out_path)
        raise

    basics = resume.get("basics")
    name = basics.get("name") if isinstance(basics, dict) else ""
    filename = export_filename(name, _jd_title(db, session) or DEFAULT_TITLE, format)
    headers = {
        "Content-Disposition": (
            f"attachment; filename*=UTF-8''{quote(filename, safe='')}"
        )
    }
    return FileResponse(
        out_path,
        media_type=media_type,
        headers=headers,
        background=BackgroundTask(_remove_file, out_path),
    )


@router.get("/{session_id}/resume/print", response_class=HTMLResponse)
def print_resume(
    session: SessionRecord = Depends(get_session_or_404),
    db: Session = Depends(get_db),
):
    """Print-friendly preview of the latest optimized resume.

    Deliberately exempt from ``ensure_exportable``: this page is a preview, not
    a downloadable artifact. It carries no export filename and never leaves the
    browser as a file, so letting the user inspect the layout before clearing
    fact-check warnings does not weaken the gate that protects DOCX/PDF exports.
    """
    resume = _latest_resume(db, session)
    return HTMLResponse(render_resume_html(resume))
