"""Schemas for the supplement -> rewrite -> inline-edit pipeline.

``OptimizedResume`` is the shape the rewrite stage returns and the shape the
user edits field by field afterwards. :func:`normalize_optimized` coerces
arbitrary LLM output into it without raising: the resume is normalized by
:func:`app.schemas.resume.normalize_resume`, change-log entries with unknown
types fall back to ``rewrite``, and junk entries are dropped.

The supplement schemas carry the truth gate: a brand-new experience is only
accepted when the user supplied its company/title/start/end *and* explicitly
confirmed it as true. The gate lives in the Pydantic model so it applies at the
API boundary, before any service touches the session.

``InterviewPrep`` is the interview-preparation output; :func:`normalize_interview_prep`
coerces arbitrary LLM output into it without raising, so a partial response
still yields usable advice.
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.schemas.resume import ResumeJSON, normalize_resume

CHANGE_TYPES = frozenset({"rewrite", "reorder", "keyword", "trim", "add_from_user"})


class _Model(BaseModel):
    model_config = ConfigDict(extra="ignore")


class NewExperience(_Model):
    company: str = ""
    title: str = ""
    start: str = ""
    end: str = ""
    bullets: list[str] = Field(default_factory=list)


class SupplementTarget(_Model):
    type: Literal["existing", "new_experience", "project", "skill"] = "existing"
    ref: str | None = None
    new_experience: NewExperience | None = None


class SupplementIn(_Model):
    gap_id: str = ""
    answer: str = Field(min_length=1)
    source: str = "user"
    target: SupplementTarget = Field(default_factory=SupplementTarget)
    confirmed_true: bool = False

    @model_validator(mode="after")
    def _require_confirmed_new_experience(self) -> SupplementIn:
        if self.target.type != "new_experience":
            return self
        experience = self.target.new_experience
        required = (
            experience.company.strip() if experience is not None else "",
            experience.title.strip() if experience is not None else "",
            experience.start.strip() if experience is not None else "",
            experience.end.strip() if experience is not None else "",
        )
        if not all(required):
            raise ValueError(
                "新增经历必须由用户填写公司、职位、开始时间与结束时间"
            )
        if self.confirmed_true is not True:
            raise ValueError("新增经历必须由用户确认为真实")
        return self


class SupplementsPayload(_Model):
    items: list[SupplementIn] = Field(default_factory=list)


class ChangeLogItem(_Model):
    section: str = ""
    before: str = ""
    after: str = ""
    reason: str = ""
    type: str = "rewrite"


class OptimizedResume(_Model):
    resume: ResumeJSON = Field(default_factory=ResumeJSON)
    change_log: list[ChangeLogItem] = Field(default_factory=list)
    notes: list[str] = Field(default_factory=list)


class OptimizedPatch(_Model):
    path: list[str | int] = Field(min_length=1)
    value: str | None = None


FACT_CHECK_STATUSES = frozenset({"supported", "derived", "unsupported"})
FACT_CHECK_SUMMARY_KEYS = ("supported", "derived", "unsupported")


class FactCheckClaim(_Model):
    """One factual statement extracted from the optimized resume."""

    claim: str = ""
    section: str = ""
    status: Literal["supported", "derived", "unsupported"] = "unsupported"
    evidence: str = ""
    note: str = ""


class FactCheckReport(_Model):
    claims: list[FactCheckClaim] = Field(default_factory=list)
    summary: dict[str, int] = Field(
        default_factory=lambda: {key: 0 for key in FACT_CHECK_SUMMARY_KEYS}
    )
    repaired: bool = False


def _mapping(value: object) -> dict:
    return value if isinstance(value, dict) else {}


def _text(value: object) -> str:
    return value if isinstance(value, str) else ""


def _text_list(value: object) -> list[str]:
    if not isinstance(value, list):
        return []
    return [item for item in value if isinstance(item, str)]


def _change_type(value: object) -> str:
    if isinstance(value, str) and value.strip().lower() in CHANGE_TYPES:
        return value.strip().lower()
    return "rewrite"


def _change_log(value: object) -> list[ChangeLogItem]:
    if not isinstance(value, list):
        return []
    items: list[ChangeLogItem] = []
    for entry in value:
        if not isinstance(entry, dict):
            continue
        items.append(
            ChangeLogItem(
                section=_text(entry.get("section")),
                before=_text(entry.get("before")),
                after=_text(entry.get("after")),
                reason=_text(entry.get("reason")),
                type=_change_type(entry.get("type")),
            )
        )
    return items


def normalize_optimized(data: dict | None) -> OptimizedResume:
    """Coerce arbitrary rewrite output into a well-formed :class:`OptimizedResume`."""
    raw = _mapping(data)
    return OptimizedResume(
        resume=normalize_resume(raw.get("resume")),
        change_log=_change_log(raw.get("change_log")),
        notes=_text_list(raw.get("notes")),
    )


def _claim_status(value: object) -> str:
    """Only the three known statuses pass; anything else is unsupported.

    An unknown status must never be treated as supported, or it could slip
    through the export gate.
    """
    if isinstance(value, str):
        normalized = value.strip().lower()
        if normalized in FACT_CHECK_STATUSES:
            return normalized
    return "unsupported"


def normalize_fact_check(data: dict | None) -> FactCheckReport:
    """Coerce arbitrary fact-check output into a :class:`FactCheckReport`.

    Claims without text cannot be located in the resume and are dropped; the
    summary is always recomputed from the kept claims so it can never disagree
    with them, and ``repaired`` starts false (repair is a later stage).
    """
    raw = _mapping(data)
    entries = raw.get("claims")
    claims: list[FactCheckClaim] = []
    if isinstance(entries, list):
        for entry in entries:
            item = _mapping(entry)
            claim = _text(item.get("claim")).strip()
            if not claim:
                continue
            claims.append(
                FactCheckClaim(
                    claim=claim,
                    section=_text(item.get("section")),
                    status=_claim_status(item.get("status")),
                    evidence=_text(item.get("evidence")),
                    note=_text(item.get("note")),
                )
            )

    summary = {key: 0 for key in FACT_CHECK_SUMMARY_KEYS}
    for claim in claims:
        summary[claim.status] += 1
    return FactCheckReport(claims=claims, summary=summary, repaired=False)


class PriorityGap(_Model):
    """A gap worth preparing for, ordered by importance by the model."""

    area: str = ""
    why: str = ""
    how: str = ""


class LikelyQuestion(_Model):
    question: str = ""
    why_asked: str = ""
    how_to_answer: str = ""
    evidence_to_prepare: list[str] = Field(default_factory=list)


class CapabilityItem(_Model):
    area: str = ""
    why: str = ""
    how_to_build: str = ""
    timeframe: str = ""


class InterviewPrep(_Model):
    priority_gaps: list[PriorityGap] = Field(default_factory=list)
    likely_questions: list[LikelyQuestion] = Field(default_factory=list)
    capability_plan: list[CapabilityItem] = Field(default_factory=list)


def _entries(value: object) -> list[dict]:
    """Keep only object entries; junk in a list is dropped, never raised on."""
    if not isinstance(value, list):
        return []
    return [entry for entry in value if isinstance(entry, dict)]


def _evidence(value: object) -> list[str]:
    """Coerce ``evidence_to_prepare`` to a list of strings.

    The prompt asks for a list, but a model may return a bare string or a list
    with non-string entries; neither may break the response.
    """
    if isinstance(value, str):
        return [value] if value.strip() else []
    if not isinstance(value, list):
        return []
    return [item for item in value if isinstance(item, str)]


def _priority_gaps(value: object) -> list[PriorityGap]:
    return [
        PriorityGap(
            area=_text(entry.get("area")),
            why=_text(entry.get("why")),
            how=_text(entry.get("how")),
        )
        for entry in _entries(value)
    ]


def _likely_questions(value: object) -> list[LikelyQuestion]:
    return [
        LikelyQuestion(
            question=_text(entry.get("question")),
            why_asked=_text(entry.get("why_asked")),
            how_to_answer=_text(entry.get("how_to_answer")),
            evidence_to_prepare=_evidence(entry.get("evidence_to_prepare")),
        )
        for entry in _entries(value)
    ]


def _capability_plan(value: object) -> list[CapabilityItem]:
    return [
        CapabilityItem(
            area=_text(entry.get("area")),
            why=_text(entry.get("why")),
            how_to_build=_text(entry.get("how_to_build")),
            timeframe=_text(entry.get("timeframe")),
        )
        for entry in _entries(value)
    ]


def normalize_interview_prep(data: dict | None) -> InterviewPrep:
    """Coerce arbitrary interview-prep output into an :class:`InterviewPrep`.

    Missing or malformed keys become empty lists or empty strings; this never
    raises, so a partially valid model response still produces usable advice.
    """
    raw = _mapping(data)
    return InterviewPrep(
        priority_gaps=_priority_gaps(raw.get("priority_gaps")),
        likely_questions=_likely_questions(raw.get("likely_questions")),
        capability_plan=_capability_plan(raw.get("capability_plan")),
    )
