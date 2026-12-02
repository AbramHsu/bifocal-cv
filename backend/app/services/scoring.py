"""Server-side scoring for the two match lenses.

The LLM only ever scores individual sub-items; every total is computed here
with fixed weights so the same input always produces the same number. See
design spec §7.1–§7.3.
"""

from __future__ import annotations

import math
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

__all__ = [
    "BLOCKER_CAP",
    "COMPETITIVENESS_WEIGHTS",
    "SCREENING_WEIGHTS",
    "apply_scores",
    "compute_competitiveness",
    "compute_screening",
    "weighted_score",
]

SCREENING_WEIGHTS: dict[str, int] = {
    "hard_constraints": 30,
    "must_have_coverage": 25,
    "seniority_fit": 15,
    "domain_fit": 15,
    "education_cert": 10,
    "ats_readability": 5,
}

COMPETITIVENESS_WEIGHTS: dict[str, int] = {
    "depth_of_evidence": 25,
    "impact_metrics": 25,
    "scope_ownership": 20,
    "relevance_recency": 15,
    "differentiation": 15,
}

# A blocker (location mismatch, missing licence, ...) caps the screening score
# instead of being diluted by the weighted average.
BLOCKER_CAP = 40


def _clamp_score(value: object) -> Decimal:
    """Coerce one subscore to a Decimal in [0, 100]; junk counts as 0."""
    try:
        number = float(value)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return Decimal(0)
    if math.isnan(number):
        return Decimal(0)
    number = max(0.0, min(100.0, number))
    try:
        return Decimal(str(number))
    except InvalidOperation:  # pragma: no cover - float() already validated
        return Decimal(0)


def weighted_score(subscores: list[dict], weights: dict[str, int]) -> int:
    """Fixed-weight total in 0–100; missing subscore ids count as 0.

    Rounds half-up with :class:`~decimal.Decimal`, never Python's banker's
    ``round``, so 66.5 becomes 67.
    """
    by_id: dict[str, Decimal] = {}
    for sub in subscores or []:
        if not isinstance(sub, dict):
            continue
        sub_id = sub.get("id")
        if sub_id in weights:
            by_id[sub_id] = _clamp_score(sub.get("score"))

    total = sum(
        (by_id.get(sub_id, Decimal(0)) * weight for sub_id, weight in weights.items()),
        Decimal(0),
    )
    result = (total / Decimal(100)).quantize(Decimal(1), rounding=ROUND_HALF_UP)
    return int(result)


def compute_screening(subscores: list[dict], blockers: list | None) -> int:
    score = weighted_score(subscores, SCREENING_WEIGHTS)
    if blockers:
        return min(score, BLOCKER_CAP)
    return score


def compute_competitiveness(subscores: list[dict]) -> int:
    return weighted_score(subscores, COMPETITIVENESS_WEIGHTS)


def _verdict(score: int) -> str:
    if score >= 75:
        return "high"
    if score >= 50:
        return "medium"
    return "low"


def _lens(report: dict, key: str) -> dict:
    lens = report.get(key)
    if not isinstance(lens, dict):
        lens = {}
        report[key] = lens
    return lens


def apply_scores(report: dict) -> dict:
    """Fill ``score`` and ``verdict`` on both lenses, mutating ``report``."""
    screening = _lens(report, "screening")
    screening_score = compute_screening(
        screening.get("subscores") or [],
        screening.get("blockers") or [],
    )
    screening["score"] = screening_score
    screening["verdict"] = _verdict(screening_score)

    competitiveness = _lens(report, "competitiveness")
    competitiveness_score = compute_competitiveness(competitiveness.get("subscores") or [])
    competitiveness["score"] = competitiveness_score
    competitiveness["verdict"] = _verdict(competitiveness_score)

    return report
