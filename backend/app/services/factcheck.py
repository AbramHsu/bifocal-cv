"""Fact check, one repair pass, acknowledgment, and the export gate.

The zero-fabrication guarantee is enforced server-side:

* every factual claim in the optimized resume is classified
  ``supported`` / ``derived`` / ``unsupported`` by the model, then merged with
  the deterministic checks in :mod:`app.services.evidence` (a deterministic
  issue always wins over an LLM claim with the same normalized text);
* when unsupported claims remain, exactly one ``rewrite_repair`` pass runs and
  creates a new optimized version (never a loop);
* the stored :class:`FactCheckRecord` pins the optimized version it checked, so
  a later rewrite cannot be mistaken for a checked document;
* the frontend can only ask the user to acknowledge; it can never bypass
  :func:`ensure_exportable`, which the export endpoint calls on every request.
"""

from __future__ import annotations

import json
from typing import ClassVar

from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.core.prompts import compose_system, wrap_untrusted
from app.models.entities import (
    FactCheckRecord,
    OptimizedResumeRecord,
    ResumeFileRecord,
    SessionRecord,
    SupplementRecord,
    utcnow,
)
from app.schemas.pipeline import (
    FACT_CHECK_SUMMARY_KEYS,
    normalize_fact_check,
    normalize_optimized,
)
from app.schemas.session import SessionStatus
from app.services.evidence import (
    build_fact_sets,
    check_facts,
    check_role_inflation,
    normalize_text,
)
from app.services.session_store import set_status

FACT_CHECK_ROLE = "事实核对员"
REPAIR_ROLE = "简历编辑 / 职业写作顾问"

MISSING_OPTIMIZED = "请先完成改写，再进行事实核对。"
MISSING_FACT_CHECK = "请先完成事实核对。"
FACT_CHECK_REQUIRED = "请先完成事实核对，再导出简历。"
UNSUPPORTED_CLAIMS = "改写稿中仍有无法核实的事实表述，请先修复或在确认后导出。"


class ExportBlocked(AppError):
    """The server refuses export until the fact check passes or is acknowledged."""

    _MESSAGES: ClassVar[dict[str, str]] = {
        "fact_check_required": FACT_CHECK_REQUIRED,
        "unsupported_claims": UNSUPPORTED_CLAIMS,
    }

    def __init__(
        self,
        code: str,
        issues: list | None = None,
        message: str | None = None,
    ) -> None:
        super().__init__(
            code=code,
            message=message or self._MESSAGES.get(code, FACT_CHECK_REQUIRED),
            status=409,
            issues=issues,
        )


def _latest(db: Session, model, session_id: str, *criteria):
    query = db.query(model).filter(model.session_id == session_id)
    for criterion in criteria:
        query = query.filter(criterion)
    return query.order_by(model.created_at.desc(), model.id.desc()).first()


def _latest_optimized(db: Session, session: SessionRecord) -> OptimizedResumeRecord:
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


def _latest_fact_check(
    db: Session, session: SessionRecord
) -> FactCheckRecord | None:
    return _latest(
        db,
        FactCheckRecord,
        session.id,
        FactCheckRecord.input_revision == session.input_revision,
    )


def _supplements(db: Session, session: SessionRecord) -> list[SupplementRecord]:
    """Only user-confirmed supplements may vouch for a fact.

    An unconfirmed answer has not been asserted as true by the user, so it is
    not evidence: including it would launder a fabricated claim into
    ``supported``. This mirrors the rewrite stage, which also sends only
    confirmed supplements to the model.
    """
    return (
        db.query(SupplementRecord)
        .filter(
            SupplementRecord.session_id == session.id,
            SupplementRecord.input_revision == session.input_revision,
            SupplementRecord.confirmed_true.is_(True),
        )
        .order_by(SupplementRecord.created_at.asc(), SupplementRecord.id.asc())
        .all()
    )


def _new_experience_text(target: object) -> list[str]:
    if not isinstance(target, dict):
        return []
    experience = target.get("new_experience")
    if not isinstance(experience, dict):
        return []
    parts: list[str] = []
    for key in ("company", "title", "start", "end"):
        value = experience.get(key)
        if isinstance(value, str) and value.strip():
            parts.append(value)
    bullets = experience.get("bullets")
    if isinstance(bullets, list):
        parts.extend(item for item in bullets if isinstance(item, str))
    return parts


def _supplements_text(records: list[SupplementRecord]) -> str:
    """Confirmed answers plus every field of a confirmed new experience."""
    parts: list[str] = []
    for record in records:
        if record.answer:
            parts.append(record.answer)
        parts.extend(_new_experience_text(record.target_json))
    return "\n".join(parts)


def _supplements_payload(records: list[SupplementRecord]) -> list[dict]:
    return [
        {
            "gap_id": record.gap_id,
            "answer": record.answer,
            "target": record.target_json or {},
            "confirmed_true": record.confirmed_true,
        }
        for record in records
    ]


def _flatten(value: object) -> str:
    """Recursively join every string in a JSON value."""
    if isinstance(value, str):
        return value + "\n"
    if isinstance(value, dict):
        return "".join(_flatten(item) for item in value.values())
    if isinstance(value, list):
        return "".join(_flatten(item) for item in value)
    return ""


def _deterministic_issues(
    resume_json: dict,
    supplements_text: str,
    original_text: str,
    optimized_resume: dict,
) -> list[dict]:
    """Checks that do not rely on the model: run before and after repair."""
    sources = build_fact_sets(resume_json, supplements_text)
    issues = check_facts(optimized_resume, sources, original_text)
    issues.extend(check_role_inflation(original_text, _flatten(optimized_resume)))
    return issues


def _merge_claims(claims: list[dict], issues: list[dict]) -> list[dict]:
    """Deterministic issues override a matching LLM claim, else are appended.

    Matching uses :func:`normalize_text` so whitespace/case differences cannot
    hide a deterministic finding behind a model-authored claim.
    """
    merged = list(claims)
    for issue in issues:
        key = normalize_text(issue.get("claim", ""))
        if not key:
            continue
        replaced = False
        for position, claim in enumerate(merged):
            if normalize_text(claim.get("claim", "")) == key:
                merged[position] = issue
                replaced = True
                break
        if not replaced:
            merged.append(issue)
    return merged


def _summarize(claims: list[dict]) -> dict[str, int]:
    summary = {key: 0 for key in FACT_CHECK_SUMMARY_KEYS}
    for claim in claims:
        status = claim.get("status")
        if status not in summary:
            status = "unsupported"
        summary[status] += 1
    return summary


def _repair(
    db: Session,
    session: SessionRecord,
    llm,
    optimized: OptimizedResumeRecord,
    merged: list[dict],
    resume_json: dict,
    supplements_text: str,
    original_text: str,
) -> tuple[list[dict], int]:
    """Run the single repair pass and return (merged claims, new version)."""
    unsupported = [claim for claim in merged if claim.get("status") == "unsupported"]
    system, version = compose_system(
        role=REPAIR_ROLE,
        prompt_name="rewrite_repair",
        optimized_resume_json=wrap_untrusted(
            "OPTIMIZED_JSON", json.dumps(optimized.json or {}, ensure_ascii=False)
        ),
        issues_json=wrap_untrusted(
            "ISSUES_JSON", json.dumps(unsupported, ensure_ascii=False)
        ),
        output_language="中文",
    )
    data = llm.chat_json(
        system,
        "请只修复问题清单中的无依据表述，不要改动其他内容。",
        stage="rewrite_repair",
        session_id=session.id,
        prompt_name="rewrite_repair",
        prompt_version=version,
    )

    repaired = normalize_optimized(data)
    payload = repaired.model_dump(mode="json")
    next_version = optimized.version + 1

    record = OptimizedResumeRecord(
        session_id=session.id,
        input_revision=session.input_revision,
        version=next_version,
        json=payload,
        change_log=payload["change_log"],
    )
    db.add(record)

    repaired_resume = payload["resume"]
    repaired_text = normalize_text(_flatten(repaired_resume))
    # A claim that no longer appears in the repaired resume is fixed.
    remaining = [
        claim
        for claim in merged
        if normalize_text(claim.get("claim", "")) in repaired_text
    ]
    issues = _deterministic_issues(
        resume_json, supplements_text, original_text, repaired_resume
    )
    return _merge_claims(remaining, issues), next_version


def run_fact_check(
    db: Session, session: SessionRecord, llm
) -> FactCheckRecord:
    optimized = _latest_optimized(db, session)
    resume = _latest(db, ResumeFileRecord, session.id)
    resume_json = (resume.extracted_json if resume is not None else None) or {}
    supplements = _supplements(db, session)
    supplements_text = _supplements_text(supplements)
    original_text = f"{resume.text if resume is not None else ''}\n{supplements_text}"
    optimized_payload = dict(optimized.json or {})
    optimized_resume = optimized_payload.get("resume") or {}

    # Deterministic checks always run, including on a re-check of a version
    # that was already repaired.
    issues = _deterministic_issues(
        resume_json, supplements_text, original_text, optimized_resume
    )

    system, version = compose_system(
        role=FACT_CHECK_ROLE,
        prompt_name="fact_check",
        original_resume_json=wrap_untrusted(
            "RESUME_JSON", json.dumps(resume_json, ensure_ascii=False)
        ),
        supplements_json=wrap_untrusted(
            "SUPPLEMENTS_JSON",
            json.dumps(_supplements_payload(supplements), ensure_ascii=False),
        ),
        optimized_resume_json=wrap_untrusted(
            "OPTIMIZED_JSON", json.dumps(optimized_payload, ensure_ascii=False)
        ),
        output_language="中文",
    )
    data = llm.chat_json(
        system,
        "请逐条核对改写稿中的事实性陈述。",
        stage="fact_check",
        session_id=session.id,
        prompt_name="fact_check",
        prompt_version=version,
    )
    report = normalize_fact_check(data)
    merged = _merge_claims(
        [claim.model_dump() for claim in report.claims], issues
    )

    # Repair runs once per check, and never again for a version that already
    # came out of a repair pass (otherwise re-checking would cascade versions).
    existing = _latest_fact_check(db, session)
    already_repaired = (
        existing is not None
        and existing.optimized_version == optimized.version
        and bool(existing.repaired)
    )
    repaired = False
    version_checked = optimized.version
    has_unsupported = any(
        claim.get("status") == "unsupported" for claim in merged
    )
    if has_unsupported and not already_repaired:
        merged, version_checked = _repair(
            db,
            session,
            llm,
            optimized,
            merged,
            resume_json,
            supplements_text,
            original_text,
        )
        repaired = True

    summary = _summarize(merged)
    was_repaired = repaired or already_repaired
    payload = {
        "claims": merged,
        "summary": summary,
        # A re-check of a version that already came out of repair stays marked
        # as repaired, so repeated checks can never cascade new versions.
        "repaired": was_repaired,
    }

    # One fact check per revision: a re-check replaces the previous result and
    # with it any acknowledgment of the old text.
    db.query(FactCheckRecord).filter(
        FactCheckRecord.session_id == session.id,
        FactCheckRecord.input_revision == session.input_revision,
    ).delete(synchronize_session=False)
    record = FactCheckRecord(
        session_id=session.id,
        input_revision=session.input_revision,
        optimized_version=version_checked,
        json=payload,
        repaired=was_repaired,
        acknowledged_at=None,
    )
    db.add(record)
    set_status(db, session, SessionStatus.checked)
    db.commit()
    db.refresh(record)
    return record


def acknowledge_unsupported(db: Session, session: SessionRecord) -> None:
    """Record the user's explicit acceptance of any unsupported claims."""
    record = _latest_fact_check(db, session)
    if record is None:
        raise AppError(code="missing_input", message=MISSING_FACT_CHECK, status=409)
    record.acknowledged_at = utcnow()
    db.commit()


def ensure_exportable(db: Session, session: SessionRecord) -> FactCheckRecord:
    """Server-side export gate; the frontend cannot bypass it."""
    record = _latest_fact_check(db, session)
    if record is None:
        raise ExportBlocked("fact_check_required")

    # A fact check pins the optimized version it examined. If a newer version
    # exists for the current revision, the stored result is stale and export
    # must be blocked until the new text is checked.
    latest = (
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
    if latest is not None and record.optimized_version != latest.version:
        raise ExportBlocked(
            "fact_check_required", message="事实核对结果已过期，请重新核对"
        )

    payload = record.json or {}
    summary = payload.get("summary") or {}
    try:
        unsupported = int(summary.get("unsupported") or 0)
    except (TypeError, ValueError):
        unsupported = 0
    if unsupported > 0 and record.acknowledged_at is None:
        issues = [
            claim
            for claim in payload.get("claims") or []
            if isinstance(claim, dict) and claim.get("status") == "unsupported"
        ]
        raise ExportBlocked("unsupported_claims", issues)
    return record
