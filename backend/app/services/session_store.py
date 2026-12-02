import shutil
from datetime import UTC, datetime
from uuid import uuid4

from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.models.entities import (
    ExtraContextRecord,
    FactCheckRecord,
    InterviewPrepRecord,
    JdAnalysisRecord,
    LlmCallRecord,
    MatchReportRecord,
    OptimizedResumeRecord,
    ResumeFileRecord,
    SessionRecord,
    SupplementRecord,
    utcnow,
)
from app.schemas.session import SessionStatus

# Child tables in dependency order (deepest first) for bulk deletes.
_CHILD_MODELS = (
    SupplementRecord,
    FactCheckRecord,
    InterviewPrepRecord,
    OptimizedResumeRecord,
    MatchReportRecord,
    ExtraContextRecord,
    JdAnalysisRecord,
    ResumeFileRecord,
    LlmCallRecord,
)


def _iso(value: datetime | None) -> str | None:
    if value is None:
        return None
    if value.tzinfo is None:
        value = value.replace(tzinfo=UTC)
    return value.astimezone(UTC).isoformat()


def touch(session: SessionRecord) -> None:
    session.updated_at = utcnow()


def create_session(db: Session, title: str = "") -> SessionRecord:
    session = SessionRecord(id=str(uuid4()), title=title)
    db.add(session)
    db.commit()
    db.refresh(session)
    return session


def get_session(db: Session, session_id: str) -> SessionRecord:
    session = db.get(SessionRecord, session_id)
    if session is None:
        raise LookupError(f"session not found: {session_id}")
    return session


def list_sessions(db: Session, limit: int = 50) -> list[SessionRecord]:
    return (
        db.query(SessionRecord)
        .order_by(SessionRecord.updated_at.desc())
        .limit(limit)
        .all()
    )


def set_status(db: Session, session: SessionRecord, status: SessionStatus | str) -> None:
    session.status = status.value if isinstance(status, SessionStatus) else str(status)
    touch(session)


def _has_jd(db: Session, session_id: str) -> bool:
    return (
        db.query(JdAnalysisRecord.id)
        .filter(JdAnalysisRecord.session_id == session_id)
        .first()
        is not None
    )


def _has_resume(db: Session, session_id: str) -> bool:
    return (
        db.query(ResumeFileRecord.id)
        .filter(ResumeFileRecord.session_id == session_id)
        .first()
        is not None
    )


def invalidate_downstream(db: Session, session: SessionRecord) -> None:
    """Bump the input revision and reset status to the newest usable input.

    Historical derived rows are kept so the user can see past work, but
    ``session_detail`` hides anything whose revision is not current.
    """
    session.input_revision += 1
    if _has_jd(db, session.id):
        session.status = SessionStatus.jd_ready.value
    elif _has_resume(db, session.id):
        session.status = SessionStatus.resume_ready.value
    else:
        session.status = SessionStatus.created.value
    touch(session)


def delete_session(
    db: Session, session_id: str, settings: Settings | None = None
) -> None:
    session = db.get(SessionRecord, session_id)
    if session is None:
        raise LookupError(f"session not found: {session_id}")
    settings = settings or get_settings()
    for model in _CHILD_MODELS:
        db.query(model).filter(model.session_id == session_id).delete(
            synchronize_session=False
        )
    shutil.rmtree(settings.data_dir / "uploads" / session_id, ignore_errors=True)
    db.delete(session)
    db.commit()


def clear_all(db: Session, settings: Settings | None = None) -> None:
    settings = settings or get_settings()
    for model in _CHILD_MODELS:
        db.query(model).delete(synchronize_session=False)
    db.query(SessionRecord).delete(synchronize_session=False)
    db.commit()
    shutil.rmtree(settings.data_dir / "uploads", ignore_errors=True)


def _latest(db: Session, model, session_id: str, *criteria):
    query = db.query(model).filter(model.session_id == session_id)
    for criterion in criteria:
        query = query.filter(criterion)
    return query.order_by(model.created_at.desc(), model.id.desc()).first()


def session_detail(db: Session, session: SessionRecord) -> dict:
    sid = session.id
    revision = session.input_revision

    resume = _latest(db, ResumeFileRecord, sid)
    jd = _latest(db, JdAnalysisRecord, sid)
    context = _latest(db, ExtraContextRecord, sid)

    report = _latest(
        db, MatchReportRecord, sid, MatchReportRecord.input_revision == revision
    )
    supplements = (
        db.query(SupplementRecord)
        .filter(
            SupplementRecord.session_id == sid,
            SupplementRecord.input_revision == revision,
        )
        .order_by(SupplementRecord.created_at.asc(), SupplementRecord.id.asc())
        .all()
    )
    optimized = (
        db.query(OptimizedResumeRecord)
        .filter(
            OptimizedResumeRecord.session_id == sid,
            OptimizedResumeRecord.input_revision == revision,
        )
        .order_by(
            OptimizedResumeRecord.version.desc(),
            OptimizedResumeRecord.created_at.desc(),
        )
        .first()
    )
    fact_check = _latest(
        db, FactCheckRecord, sid, FactCheckRecord.input_revision == revision
    )
    interview_prep = _latest(
        db, InterviewPrepRecord, sid, InterviewPrepRecord.input_revision == revision
    )

    optimized_payload = None
    if optimized is not None:
        optimized_payload = dict(optimized.json or {})
        optimized_payload.setdefault("resume", {})
        if optimized_payload.get("change_log") is None:
            optimized_payload["change_log"] = optimized.change_log or []
        if optimized_payload.get("notes") is None:
            optimized_payload["notes"] = []
        optimized_payload["version"] = optimized.version
        optimized_payload["id"] = optimized.id

    fact_check_payload = None
    if fact_check is not None:
        fact_check_payload = dict(fact_check.json or {})
        fact_check_payload.setdefault("claims", [])
        fact_check_payload.setdefault("summary", {})
        fact_check_payload["repaired"] = fact_check.repaired
        fact_check_payload["acknowledged_at"] = _iso(fact_check.acknowledged_at)

    return {
        "id": session.id,
        "title": session.title,
        "status": session.status,
        "input_revision": session.input_revision,
        "created_at": _iso(session.created_at),
        "updated_at": _iso(session.updated_at),
        "resume": None
        if resume is None
        else {
            "json": resume.extracted_json,
            "parse_status": resume.parse_status,
            "original_filename": resume.original_filename,
        },
        "jd": None
        if jd is None
        else {"json": jd.analyzed_json, "raw_text": jd.raw_text},
        "context": None if context is None else {"text": context.text},
        "report": None if report is None else report.json,
        "supplements": [
            {
                "gap_id": supplement.gap_id,
                "answer": supplement.answer,
                "target": supplement.target_json,
                "confirmed_true": supplement.confirmed_true,
            }
            for supplement in supplements
        ],
        "optimized": optimized_payload,
        "fact_check": fact_check_payload,
        "interview_prep": None if interview_prep is None else interview_prep.json,
    }
