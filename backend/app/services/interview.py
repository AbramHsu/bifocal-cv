"""Interview preparation: priority gaps, likely questions, capability plan.

The advice is grounded in two artifacts from the same input revision: the match
report and the latest optimized resume. Both are sent to the model as data;
only the model's own analysis comes back. One current prep is kept per
revision, so regenerating replaces the previous advice instead of stacking it.
"""

from __future__ import annotations

import json

from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.core.prompts import compose_system, wrap_untrusted
from app.models.entities import (
    InterviewPrepRecord,
    MatchReportRecord,
    OptimizedResumeRecord,
    SessionRecord,
)
from app.schemas.pipeline import normalize_interview_prep
from app.schemas.session import SessionStatus
from app.services.session_store import set_status

INTERVIEW_ROLE = "用人经理 + 职业教练"

MISSING_INTERVIEW_INPUT = "请先完成匹配分析与改写，再生成面试准备。"


def _latest(db: Session, model, session_id: str, *criteria):
    query = db.query(model).filter(model.session_id == session_id)
    for criterion in criteria:
        query = query.filter(criterion)
    return query.order_by(model.created_at.desc(), model.id.desc()).first()


def _latest_optimized(
    db: Session, session: SessionRecord
) -> OptimizedResumeRecord:
    return (
        db.query(OptimizedResumeRecord)
        .filter(
            OptimizedResumeRecord.session_id == session.id,
            OptimizedResumeRecord.input_revision == session.input_revision,
        )
        .order_by(
            OptimizedResumeRecord.version.desc(),
            OptimizedResumeRecord.created_at.desc(),
        )
        .first()
    )


def _require_inputs(
    db: Session, session: SessionRecord
) -> tuple[MatchReportRecord, OptimizedResumeRecord]:
    report = _latest(
        db,
        MatchReportRecord,
        session.id,
        MatchReportRecord.input_revision == session.input_revision,
    )
    optimized = _latest_optimized(db, session)
    if report is None or optimized is None:
        raise AppError(
            code="missing_input", message=MISSING_INTERVIEW_INPUT, status=409
        )
    return report, optimized


def run_interview_prep(
    db: Session, session: SessionRecord, llm
) -> InterviewPrepRecord:
    report, optimized = _require_inputs(db, session)

    system, version = compose_system(
        role=INTERVIEW_ROLE,
        prompt_name="interview_prep",
        match_json=wrap_untrusted(
            "MATCH_JSON", json.dumps(report.json or {}, ensure_ascii=False)
        ),
        optimized_resume_json=wrap_untrusted(
            "OPTIMIZED_JSON", json.dumps(optimized.json or {}, ensure_ascii=False)
        ),
        output_language="中文",
    )
    data = llm.chat_json(
        system,
        "请基于匹配报告与改写后的简历准备面试方案。",
        stage="interview_prep",
        session_id=session.id,
        prompt_name="interview_prep",
        prompt_version=version,
    )
    payload = normalize_interview_prep(data).model_dump(mode="json")

    # One current prep per revision: regenerating replaces the old advice.
    db.query(InterviewPrepRecord).filter(
        InterviewPrepRecord.session_id == session.id,
        InterviewPrepRecord.input_revision == session.input_revision,
    ).delete(synchronize_session=False)

    record = InterviewPrepRecord(
        session_id=session.id,
        input_revision=session.input_revision,
        json=payload,
    )
    db.add(record)
    set_status(db, session, SessionStatus.prepped)
    db.commit()
    db.refresh(record)
    return record
