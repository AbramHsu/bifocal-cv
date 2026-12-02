"""One-round supplements, versioned rewrite, and inline optimized edits.

The user answers every analysis gap in a single round: ``save_supplements``
replaces the current revision's whole supplement set instead of appending,
because the set is an answer to the current analysis, not a new input (it does
not bump ``input_revision``). ``run_rewrite`` then turns the confirmed
supplements into a new ``OptimizedResume`` version; history is never
overwritten. ``apply_optimized_patch`` lets the user fix one field inline and
drops the current fact-check result so the UI must re-check the edited text.
"""

from __future__ import annotations

import copy
import json
from datetime import timedelta

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.core.prompts import compose_system, wrap_untrusted
from app.models.entities import (
    ExtraContextRecord,
    FactCheckRecord,
    JdAnalysisRecord,
    MatchReportRecord,
    OptimizedResumeRecord,
    ResumeFileRecord,
    SessionRecord,
    SupplementRecord,
    utcnow,
)
from app.schemas.pipeline import (
    OptimizedResume,
    SupplementIn,
    normalize_optimized,
)
from app.schemas.session import SessionStatus
from app.services.session_store import set_status

REWRITE_ROLE = "简历编辑 / 职业写作顾问"

MISSING_REWRITE_INPUT = "请先导入简历、完成 JD 分析与匹配分析，再进行改写。"
MISSING_OPTIMIZED = "请先完成改写，再编辑简历字段。"
INVALID_PATH = "编辑路径无效。"


def _latest(db: Session, model, session_id: str, *criteria):
    query = db.query(model).filter(model.session_id == session_id)
    for criterion in criteria:
        query = query.filter(criterion)
    return query.order_by(model.created_at.desc(), model.id.desc()).first()


def _supplements(db: Session, session: SessionRecord) -> list[SupplementRecord]:
    return (
        db.query(SupplementRecord)
        .filter(
            SupplementRecord.session_id == session.id,
            SupplementRecord.input_revision == session.input_revision,
        )
        .order_by(SupplementRecord.created_at.asc(), SupplementRecord.id.asc())
        .all()
    )


def _supplement_payload(records: list[SupplementRecord]) -> list[dict]:
    """Only confirmed supplements may enter the rewrite.

    ``answer`` is always non-empty and every record was written by the user,
    so the prompt receives the gap id, the answer and its placement target.
    """
    return [
        {
            "gap_id": record.gap_id,
            "answer": record.answer,
            "target": record.target_json or {},
            "confirmed_true": record.confirmed_true,
        }
        for record in records
        if record.confirmed_true
    ]


def save_supplements(
    db: Session, session: SessionRecord, items: list[SupplementIn]
) -> list[SupplementRecord]:
    """Replace the current revision's supplement set with ``items``."""
    db.query(SupplementRecord).filter(
        SupplementRecord.session_id == session.id,
        SupplementRecord.input_revision == session.input_revision,
    ).delete(synchronize_session=False)

    now = utcnow()
    records = [
        SupplementRecord(
            session_id=session.id,
            input_revision=session.input_revision,
            gap_id=item.gap_id,
            answer=item.answer,
            target_json=item.target.model_dump(mode="json"),
            confirmed_true=item.confirmed_true,
            # Keep the submitted order even if the clock is too coarse.
            created_at=now + timedelta(microseconds=position),
        )
        for position, item in enumerate(items)
    ]
    db.add_all(records)
    # Supplements answer the current analysis; they must not bump the revision.
    set_status(db, session, SessionStatus.supplemented)
    db.commit()
    for record in records:
        db.refresh(record)
    return records


def _require_rewrite_inputs(
    db: Session, session: SessionRecord
) -> tuple[ResumeFileRecord, JdAnalysisRecord, MatchReportRecord]:
    resume = _latest(db, ResumeFileRecord, session.id)
    jd = _latest(db, JdAnalysisRecord, session.id)
    report = _latest(
        db,
        MatchReportRecord,
        session.id,
        MatchReportRecord.input_revision == session.input_revision,
    )
    if resume is None or jd is None or report is None:
        raise AppError(
            code="missing_input", message=MISSING_REWRITE_INPUT, status=409
        )
    return resume, jd, report


def _context_text(db: Session, session_id: str) -> str:
    record = _latest(db, ExtraContextRecord, session_id)
    return record.text if record is not None else ""


def _user_message(context_text: str) -> str:
    message = "请依据匹配报告与用户补充改写这份简历。"
    if context_text:
        # Extra context may guide emphasis only; it is never a candidate fact.
        message += (
            "\n\n以下是用户对目标公司/团队的额外了解，只用于决定如何组织与"
            "突出简历，不能当作候选人的新事实：\n"
            + wrap_untrusted("EXTRA_CONTEXT", context_text)
        )
    return message


def run_rewrite(
    db: Session, session: SessionRecord, llm
) -> OptimizedResumeRecord:
    resume, jd, report = _require_rewrite_inputs(db, session)
    supplements = _supplements(db, session)
    context_text = _context_text(db, session.id)

    system, version = compose_system(
        role=REWRITE_ROLE,
        prompt_name="rewrite",
        resume_json=wrap_untrusted(
            "RESUME_JSON", json.dumps(resume.extracted_json or {}, ensure_ascii=False)
        ),
        jd_json=wrap_untrusted(
            "JD_JSON", json.dumps(jd.analyzed_json or {}, ensure_ascii=False)
        ),
        match_json=wrap_untrusted(
            "MATCH_JSON", json.dumps(report.json or {}, ensure_ascii=False)
        ),
        supplements_json=wrap_untrusted(
            "SUPPLEMENTS_JSON",
            json.dumps(_supplement_payload(supplements), ensure_ascii=False),
        ),
        output_language="中文",
    )

    data = llm.chat_json(
        system,
        _user_message(context_text),
        stage="rewrite",
        session_id=session.id,
        prompt_name="rewrite",
        prompt_version=version,
    )
    optimized: OptimizedResume = normalize_optimized(data)

    previous = (
        db.query(func.max(OptimizedResumeRecord.version))
        .filter(
            OptimizedResumeRecord.session_id == session.id,
            OptimizedResumeRecord.input_revision == session.input_revision,
        )
        .scalar()
    )
    next_version = (previous or 0) + 1

    payload = optimized.model_dump(mode="json")
    record = OptimizedResumeRecord(
        session_id=session.id,
        input_revision=session.input_revision,
        version=next_version,
        json=payload,
        change_log=payload["change_log"],
    )
    db.add(record)
    # A fact check belongs to one optimized version; the new version has not
    # been checked, so an older result must not be shown as current.
    db.query(FactCheckRecord).filter(
        FactCheckRecord.session_id == session.id,
        FactCheckRecord.input_revision == session.input_revision,
    ).delete(synchronize_session=False)
    set_status(db, session, SessionStatus.rewritten)
    db.commit()
    db.refresh(record)
    return record


def _latest_optimized(
    db: Session, session: SessionRecord
) -> OptimizedResumeRecord:
    record = (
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
    if record is None:
        raise AppError(code="missing_input", message=MISSING_OPTIMIZED, status=409)
    return record


def _invalid_path() -> AppError:
    return AppError(code="invalid_path", message=INVALID_PATH)


def _is_index(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def set_path(document: dict, path: list[str | int], value: str | None) -> None:
    """Apply ``path`` to ``document`` in place.

    Dict keys and list indices are replaced; a ``None`` value clears a dict
    field or removes a list item. Any segment that does not resolve raises
    ``AppError(422, "invalid_path")`` and leaves the caller's copy untouched.
    """
    if not path:
        raise _invalid_path()

    current: object = document
    for segment in path[:-1]:
        if isinstance(current, dict):
            if not isinstance(segment, str) or segment not in current:
                raise _invalid_path()
            current = current[segment]
        elif isinstance(current, list):
            if not _is_index(segment) or not (0 <= segment < len(current)):
                raise _invalid_path()
            current = current[segment]
        else:
            raise _invalid_path()

    last = path[-1]
    if isinstance(current, dict):
        if not isinstance(last, str) or last not in current:
            raise _invalid_path()
        if value is None:
            del current[last]
        else:
            current[last] = value
    elif isinstance(current, list):
        if not _is_index(last) or not (0 <= last < len(current)):
            raise _invalid_path()
        if value is None:
            current.pop(last)
        else:
            current[last] = value
    else:
        raise _invalid_path()


def apply_optimized_patch(
    db: Session,
    session: SessionRecord,
    path: list[str | int],
    value: str | None,
) -> OptimizedResumeRecord:
    """Apply one inline edit to the latest current-revision rewrite."""
    record = _latest_optimized(db, session)

    payload = copy.deepcopy(record.json or {})
    if not isinstance(payload, dict):
        payload = {}
    set_path(payload, path, value)

    record.json = payload
    if isinstance(payload.get("change_log"), list):
        record.change_log = payload["change_log"]

    # The edited text has not been checked; require a fresh fact check.
    db.query(FactCheckRecord).filter(
        FactCheckRecord.session_id == session.id,
        FactCheckRecord.input_revision == session.input_revision,
    ).delete(synchronize_session=False)

    db.commit()
    db.refresh(record)
    return record
