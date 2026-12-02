"""Turn an uploaded or pasted resume into a :class:`ResumeJSON`.

Extraction is a single LLM call whose system prompt is assembled from the
``resume_extract`` template. The resume text is wrapped as untrusted data so
instructions inside a resume are never followed. The raw text is stored
verbatim on ``ResumeFileRecord.text`` because later quote validation and
fact-checking depend on it.
"""

from __future__ import annotations

from fastapi import UploadFile
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.errors import AppError
from app.core.prompts import compose_system, wrap_untrusted
from app.models.entities import ResumeFileRecord, SessionRecord
from app.schemas.resume import ResumeJSON, normalize_resume
from app.schemas.session import SessionStatus
from app.services.session_store import invalidate_downstream, set_status
from app.services.text_extract import TextExtractError, extract_text
from app.services.uploads import safe_filename, save_upload

_SCAN_HINT = (
    "PDF 中未检测到文本层，可能是扫描件（图片型 PDF）。"
    "请改用「粘贴文本」方式导入简历，或上传包含可复制文本的 PDF。"
)


def parse_resume(text: str, llm, *, session_id: str) -> ResumeJSON:
    system, version = compose_system(
        role="简历结构化抽取引擎",
        prompt_name="resume_extract",
        resume_text=wrap_untrusted("RESUME_TEXT", text),
    )
    data = llm.chat_json(
        system,
        "请抽取这份简历。",
        stage="resume_extract",
        session_id=session_id,
        prompt_name="resume_extract",
        prompt_version=version,
    )
    return normalize_resume(data)


def _extract_error(exc: TextExtractError) -> AppError:
    message = _SCAN_HINT if exc.code == "no_text_layer" else exc.message
    return AppError(code=exc.code, message=message)


def _store(
    db: Session,
    session: SessionRecord,
    *,
    text: str,
    original_filename: str,
    storage_path: str,
    resume: ResumeJSON,
) -> ResumeFileRecord:
    # One resume per session: drop the previous row so session_detail always
    # shows the latest input.
    db.query(ResumeFileRecord).filter(
        ResumeFileRecord.session_id == session.id
    ).delete(synchronize_session=False)

    record = ResumeFileRecord(
        session_id=session.id,
        original_filename=original_filename,
        storage_path=storage_path,
        text=text,
        extracted_json=resume.model_dump(mode="json"),
        parse_status="ok",
    )
    db.add(record)
    # Flush so downstream status checks see the new resume row.
    db.flush()
    set_status(db, session, SessionStatus.resume_ready)
    invalidate_downstream(db, session)
    db.commit()
    db.refresh(record)
    return record


def save_resume_upload(
    db: Session,
    session: SessionRecord,
    upload: UploadFile,
    llm,
    *,
    settings: Settings | None = None,
) -> ResumeFileRecord:
    settings = settings or get_settings()
    dest_dir = settings.data_dir / "uploads" / session.id
    try:
        path = save_upload(upload, dest_dir, settings.max_upload_bytes)
    except ValueError as exc:
        raise AppError(code="invalid_upload", message=str(exc)) from exc

    try:
        text = extract_text(path)
    except TextExtractError as exc:
        path.unlink(missing_ok=True)
        raise _extract_error(exc) from exc

    resume = parse_resume(text, llm, session_id=session.id)
    return _store(
        db,
        session,
        text=text,
        original_filename=safe_filename(upload.filename or ""),
        storage_path=str(path),
        resume=resume,
    )


def save_resume_text(
    db: Session,
    session: SessionRecord,
    text: str,
    llm,
    *,
    settings: Settings | None = None,
) -> ResumeFileRecord:
    settings = settings or get_settings()
    if not text or not text.strip():
        raise AppError(code="empty_text", message="请粘贴简历文本后再提交。")

    resume = parse_resume(text, llm, session_id=session.id)
    return _store(
        db,
        session,
        text=text,
        original_filename="",
        storage_path="",
        resume=resume,
    )
