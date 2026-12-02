"""JD analysis, user corrections, and the optional extra-context background.

``save_jd`` turns pasted JD text into a :class:`JdAnalysis` with one LLM call
and replaces the session's existing JD row, so the latest text and payload
always win. ``update_jd`` stores the user's edited payload verbatim (normalized,
never re-analyzed) while keeping the original ``raw_text``. Both bump the input
revision because every downstream artifact depends on the JD.

``save_context`` only stores the free-form company/team background; it does not
call the LLM. Because the context is an analysis input, saving it invalidates
downstream artifacts, then promotes the status to ``context_ready`` when a
resume and a JD both exist.
"""

from __future__ import annotations

from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.core.prompts import compose_system, wrap_untrusted
from app.models.entities import ExtraContextRecord, JdAnalysisRecord, SessionRecord
from app.schemas.jd import JdAnalysis, normalize_jd
from app.schemas.session import SessionStatus
from app.services.session_store import (
    _has_jd,
    _has_resume,
    invalidate_downstream,
    set_status,
)

JD_ROLE = "JD 结构化分析引擎"


def analyze_jd(text: str, llm, *, session_id: str) -> JdAnalysis:
    system, version = compose_system(
        role=JD_ROLE,
        prompt_name="jd_analyze",
        jd_text=wrap_untrusted("JD_TEXT", text),
    )
    data = llm.chat_json(
        system,
        "请分析这份 JD。",
        stage="jd_analyze",
        session_id=session_id,
        prompt_name="jd_analyze",
        prompt_version=version,
    )
    return normalize_jd(data)


def _latest_jd(db: Session, session_id: str) -> JdAnalysisRecord | None:
    return (
        db.query(JdAnalysisRecord)
        .filter(JdAnalysisRecord.session_id == session_id)
        .order_by(JdAnalysisRecord.created_at.desc(), JdAnalysisRecord.id.desc())
        .first()
    )


def save_jd(db: Session, session: SessionRecord, raw_text: str, llm) -> JdAnalysisRecord:
    if not raw_text or not raw_text.strip():
        raise AppError(code="empty_text", message="请粘贴 JD 文本后再提交。")

    analysis = analyze_jd(raw_text, llm, session_id=session.id)

    # One JD per session: the newest analysis replaces the previous row.
    db.query(JdAnalysisRecord).filter(
        JdAnalysisRecord.session_id == session.id
    ).delete(synchronize_session=False)
    record = JdAnalysisRecord(
        session_id=session.id,
        raw_text=raw_text,
        analyzed_json=analysis.model_dump(mode="json"),
    )
    db.add(record)
    # Flush so invalidate_downstream sees the new JD row.
    db.flush()
    invalidate_downstream(db, session)
    set_status(db, session, SessionStatus.jd_ready)
    db.commit()
    db.refresh(record)
    return record


def update_jd(
    db: Session, session: SessionRecord, payload: JdAnalysis
) -> JdAnalysisRecord:
    record = _latest_jd(db, session.id)
    if record is None:
        raise AppError(
            code="jd_missing", message="还没有 JD 分析结果", status=404
        )

    normalized = normalize_jd(payload.model_dump(mode="json"))
    # The user's edits replace the derived payload; the source text stays.
    record.analyzed_json = normalized.model_dump(mode="json")
    db.flush()
    invalidate_downstream(db, session)
    set_status(db, session, SessionStatus.jd_ready)
    db.commit()
    db.refresh(record)
    return record


def save_context(
    db: Session, session: SessionRecord, text: str
) -> ExtraContextRecord:
    record = (
        db.query(ExtraContextRecord)
        .filter(ExtraContextRecord.session_id == session.id)
        .order_by(ExtraContextRecord.created_at.desc(), ExtraContextRecord.id.desc())
        .first()
    )
    if record is None:
        record = ExtraContextRecord(session_id=session.id, text=text)
        db.add(record)
    else:
        record.text = text

    # Extra context is an input like the resume and the JD: any change bumps
    # the revision so derived artifacts (report, supplements, rewrite, ...)
    # become stale instead of being shown as if still valid.
    invalidate_downstream(db, session)
    if _has_resume(db, session.id) and _has_jd(db, session.id):
        set_status(db, session, SessionStatus.context_ready)

    db.commit()
    db.refresh(record)
    return record
