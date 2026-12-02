"""Dual-lens match analysis.

One LLM call reads the structured resume, the structured JD, and the optional
extra context, and drafts both readings: screening probability and interview
competitiveness. The backend then (1) overwrites both lens totals with the
fixed-weight scores, and (2) drops any evidence quote that does not appear
verbatim in the resume text. A match with an invented quote is a hallucinated
strength, so it is removed rather than repaired.
"""

from __future__ import annotations

import json

from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.core.prompts import compose_system, wrap_untrusted
from app.models.entities import (
    ExtraContextRecord,
    JdAnalysisRecord,
    MatchReportRecord,
    ResumeFileRecord,
    SessionRecord,
)
from app.schemas.match import normalize_match
from app.schemas.session import SessionStatus
from app.services.evidence import quote_supported
from app.services.scoring import apply_scores
from app.services.session_store import set_status

MATCH_ROLE = "简历与 JD 匹配评估引擎"

MISSING_INPUT_MESSAGE = "请先导入简历并完成 JD 分析，再进行匹配分析。"


def _latest(db: Session, model, session_id: str):
    return (
        db.query(model)
        .filter(model.session_id == session_id)
        .order_by(model.created_at.desc(), model.id.desc())
        .first()
    )


def _require_inputs(
    db: Session, session_id: str
) -> tuple[ResumeFileRecord, JdAnalysisRecord]:
    resume = _latest(db, ResumeFileRecord, session_id)
    jd = _latest(db, JdAnalysisRecord, session_id)
    if resume is None or jd is None:
        raise AppError(
            code="missing_input", message=MISSING_INPUT_MESSAGE, status=409
        )
    return resume, jd


def _context_text(db: Session, session_id: str) -> str:
    record = _latest(db, ExtraContextRecord, session_id)
    return record.text if record is not None else ""


def _compose(
    resume: ResumeFileRecord,
    jd: JdAnalysisRecord,
    context_text: str,
) -> tuple[str, str]:
    return compose_system(
        role=MATCH_ROLE,
        prompt_name="match",
        resume_json=wrap_untrusted(
            "RESUME_JSON", json.dumps(resume.extracted_json or {}, ensure_ascii=False)
        ),
        jd_json=wrap_untrusted(
            "JD_JSON", json.dumps(jd.analyzed_json or {}, ensure_ascii=False)
        ),
        # Context is background only; when absent the section stays empty.
        extra_context=wrap_untrusted("EXTRA_CONTEXT", context_text)
        if context_text
        else "",
        output_language="中文",
    )


def _keep_supported_matches(matches: list[dict], resume_text: str) -> list[dict]:
    kept: list[dict] = []
    for match in matches or []:
        if not isinstance(match, dict):
            continue
        quote = match.get("resume_quote")
        if quote_supported(quote if isinstance(quote, str) else "", resume_text):
            kept.append(match)
    return kept


def run_match(
    db: Session, session: SessionRecord, llm
) -> MatchReportRecord:
    resume, jd = _require_inputs(db, session.id)
    system, version = _compose(resume, jd, _context_text(db, session.id))

    data = llm.chat_json(
        system,
        "请评估这份简历与 JD 的匹配情况。",
        stage="match",
        session_id=session.id,
        prompt_name="match",
        prompt_version=version,
    )

    report = normalize_match(data)
    # model_dump() is detached; store the dict apply_scores returns.
    scored = apply_scores(report.model_dump())
    scored["matches"] = _keep_supported_matches(
        scored.get("matches") or [], resume.text or ""
    )

    # One report per revision: re-analysis replaces the previous result.
    db.query(MatchReportRecord).filter(
        MatchReportRecord.session_id == session.id,
        MatchReportRecord.input_revision == session.input_revision,
    ).delete(synchronize_session=False)
    record = MatchReportRecord(
        session_id=session.id,
        input_revision=session.input_revision,
        json=scored,
    )
    db.add(record)
    set_status(db, session, SessionStatus.analyzed)
    db.commit()
    db.refresh(record)
    return record
