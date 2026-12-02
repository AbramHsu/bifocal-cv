"""Schemas for the dual-lens match report.

Two independent readings are kept side by side: screening probability
(recruiter / ATS view) and interview competitiveness (hiring-manager view).
The model only scores sub-items and drafts the narrative; both lens totals and
verdicts are recomputed server-side by :mod:`app.services.scoring`.

:func:`normalize_match` coerces arbitrary LLM output into this shape. It never
raises on malformed input: missing keys default, junk entries are dropped, and
unknown enum values fall back to a safe choice.
"""

from __future__ import annotations

import math

from pydantic import BaseModel, ConfigDict, Field

VERDICTS = frozenset({"high", "medium", "low"})
STRENGTHS = frozenset({"strong", "partial"})
SEVERITIES = frozenset({"blocking", "important", "nice"})


class _Model(BaseModel):
    model_config = ConfigDict(extra="ignore")


class SubScore(_Model):
    id: str = ""
    score: int = 0
    rationale: str = ""
    evidence: list[str] = Field(default_factory=list)


class Blocker(_Model):
    requirement_id: str = ""
    text: str = ""


class Lens(_Model):
    score: int = 0
    verdict: str = "medium"
    subscores: list[SubScore] = Field(default_factory=list)


class ScreeningLens(Lens):
    blockers: list[Blocker] = Field(default_factory=list)


class CompetitivenessLens(Lens):
    pass


class MatchItem(_Model):
    requirement_id: str = ""
    requirement: str = ""
    resume_quote: str = ""
    resume_section: str = ""
    strength: str = "strong"
    why: str = ""


class Gap(_Model):
    id: str = ""
    requirement: str = ""
    severity: str = "important"
    why_it_matters: str = ""
    interview_risk: str = ""
    ask_user: str = ""
    suggested_supplement_hint: str = ""


class MatchReport(_Model):
    screening: ScreeningLens = Field(default_factory=ScreeningLens)
    competitiveness: CompetitivenessLens = Field(default_factory=CompetitivenessLens)
    summary: str = ""
    matches: list[MatchItem] = Field(default_factory=list)
    gaps: list[Gap] = Field(default_factory=list)


def _mapping(value: object) -> dict:
    return value if isinstance(value, dict) else {}


def _dicts(value: object) -> list[dict]:
    if not isinstance(value, list):
        return []
    return [dict(item) for item in value if isinstance(item, dict)]


def _text(value: object) -> str:
    return value if isinstance(value, str) else ""


def _score(value: object) -> int:
    """Coerce a subscore to an integer in [0, 100]; junk counts as 0."""
    if isinstance(value, bool):
        return 0
    try:
        number = float(value)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return 0
    if math.isnan(number):
        return 0
    number = max(0.0, min(100.0, number))
    return int(number + 0.5)


def _option(value: object, allowed: frozenset[str], default: str) -> str:
    if isinstance(value, str):
        candidate = value.strip().lower()
        if candidate in allowed:
            return candidate
    return default


def _evidence(value: object) -> list[str]:
    """Keep string evidence; tolerate objects that carry a quote/text field."""
    if not isinstance(value, list):
        return []
    items: list[str] = []
    for entry in value:
        if isinstance(entry, str):
            if entry.strip():
                items.append(entry)
            continue
        if isinstance(entry, dict):
            for key in ("quote", "text", "evidence"):
                candidate = entry.get(key)
                if isinstance(candidate, str) and candidate.strip():
                    items.append(candidate)
                    break
    return items


def _subscores(value: object) -> list[SubScore]:
    return [
        SubScore(
            id=_text(item.get("id")),
            score=_score(item.get("score")),
            rationale=_text(item.get("rationale")),
            evidence=_evidence(item.get("evidence")),
        )
        for item in _dicts(value)
        if _text(item.get("id")).strip()
    ]


def _screening(raw: object) -> ScreeningLens:
    data = _mapping(raw)
    return ScreeningLens(
        score=_score(data.get("score")),
        verdict=_option(data.get("verdict"), VERDICTS, "medium"),
        subscores=_subscores(data.get("subscores")),
        blockers=[
            Blocker(
                requirement_id=_text(item.get("requirement_id")),
                text=_text(item.get("text")),
            )
            for item in _dicts(data.get("blockers"))
        ],
    )


def _competitiveness(raw: object) -> CompetitivenessLens:
    data = _mapping(raw)
    return CompetitivenessLens(
        score=_score(data.get("score")),
        verdict=_option(data.get("verdict"), VERDICTS, "medium"),
        subscores=_subscores(data.get("subscores")),
    )


def _matches(raw: object) -> list[MatchItem]:
    return [
        MatchItem(
            requirement_id=_text(item.get("requirement_id")),
            requirement=_text(item.get("requirement")),
            resume_quote=_text(item.get("resume_quote")),
            resume_section=_text(item.get("resume_section")),
            strength=_option(item.get("strength"), STRENGTHS, "strong"),
            why=_text(item.get("why")),
        )
        for item in _dicts(raw)
    ]


def _gaps(raw: object) -> list[Gap]:
    gaps: list[Gap] = []
    used: set[str] = set()
    for position, item in enumerate(_dicts(raw), start=1):
        provided = _text(item.get("id")).strip()
        gap_id = provided
        if not gap_id or gap_id in used:
            gap_id = f"g{position}"
            suffix = 2
            while gap_id in used:
                gap_id = f"g{position}-{suffix}"
                suffix += 1
        used.add(gap_id)
        gaps.append(
            Gap(
                id=gap_id,
                requirement=_text(item.get("requirement")),
                severity=_option(item.get("severity"), SEVERITIES, "important"),
                why_it_matters=_text(item.get("why_it_matters")),
                interview_risk=_text(item.get("interview_risk")),
                ask_user=_text(item.get("ask_user")),
                suggested_supplement_hint=_text(
                    item.get("suggested_supplement_hint")
                ),
            )
        )
    return gaps


def normalize_match(data: dict | None) -> MatchReport:
    """Coerce arbitrary LLM output into a well-formed :class:`MatchReport`."""
    raw = _mapping(data)
    return MatchReport(
        screening=_screening(raw.get("screening")),
        competitiveness=_competitiveness(raw.get("competitiveness")),
        summary=_text(raw.get("summary")),
        matches=_matches(raw.get("matches")),
        gaps=_gaps(raw.get("gaps")),
    )
