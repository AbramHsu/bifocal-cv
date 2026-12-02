"""Deterministic fact checks that do not rely on the model behaving.

The LLM judges meaning; this module mechanically catches the parts that can
be verified: quotes that must exist verbatim, numbers/companies/titles/tech
with no source, and weak→strong verb inflation (design spec §8.2).
"""

from __future__ import annotations

import json
import re
import unicodedata
from dataclasses import dataclass, field

__all__ = [
    "FactSets",
    "build_fact_sets",
    "check_facts",
    "check_role_inflation",
    "normalize_text",
    "quote_supported",
]

_NUMBER_RE = re.compile(r"\d[\d,]*(?:\.\d+)?%?\+?")
_DATE_RE = re.compile(
    r"(?:19|20)\d{2}(?:[-/.年]\d{1,2}(?:[-/.月]\d{1,2}日?)?)?"
)

# (weak, strong) verb pairs from spec §8.4 that must not be upgraded.
_ROLE_INFLATION_PAIRS: list[tuple[str, str]] = [
    ("参与", "负责"),
    ("了解", "精通"),
    ("协助", "主导"),
    ("使用", "设计"),
]


def normalize_text(text: str) -> str:
    """NFKC-normalize, drop every whitespace character, and lowercase."""
    if not isinstance(text, str):
        text = "" if text is None else str(text)
    normalized = unicodedata.normalize("NFKC", text)
    return "".join(normalized.split()).lower()


def quote_supported(quote: str, source_text: str) -> bool:
    """True when the quote survives whitespace removal and appears in source."""
    normalized_quote = normalize_text(quote)
    if not normalized_quote:
        return False
    return normalized_quote in normalize_text(source_text)


@dataclass
class FactSets:
    """Everything the original resume + supplements can vouch for."""

    numbers: set[str] = field(default_factory=set)
    dates: set[str] = field(default_factory=set)
    companies: set[str] = field(default_factory=set)
    titles: set[str] = field(default_factory=set)
    tech: set[str] = field(default_factory=set)
    text: str = ""


def _mapping_list(value: object) -> list[dict]:
    if not isinstance(value, list):
        return []
    return [item for item in value if isinstance(item, dict)]


def _string_list(value: object) -> list[str]:
    if not isinstance(value, list):
        return []
    return [item for item in value if isinstance(item, str)]


def _add(target: set[str], value: object) -> None:
    if isinstance(value, str):
        normalized = normalize_text(value)
        if normalized:
            target.add(normalized)


def build_fact_sets(resume: dict, supplements_text: str) -> FactSets:
    """Collect the facts an optimized resume is allowed to claim."""
    data = resume if isinstance(resume, dict) else {}
    dump = json.dumps(data, ensure_ascii=False, default=str)
    combined_text = normalize_text(f"{dump}\n{supplements_text or ''}")

    companies: set[str] = set()
    titles: set[str] = set()
    tech: set[str] = set()

    for entry in _mapping_list(data.get("experience")):
        _add(companies, entry.get("company"))
        _add(titles, entry.get("title"))

    for project in _mapping_list(data.get("projects")):
        _add(titles, project.get("role"))
        for item in _string_list(project.get("tech")):
            _add(tech, item)

    for group in _mapping_list(data.get("skills")):
        for item in _string_list(group.get("items")):
            _add(tech, item)

    return FactSets(
        numbers=set(_NUMBER_RE.findall(combined_text)),
        dates=set(_DATE_RE.findall(combined_text)),
        companies=companies,
        titles=titles,
        tech=tech,
        text=combined_text,
    )


def _issue(claim: str, section: str, note: str) -> dict:
    return {
        "claim": claim,
        "section": section,
        "status": "unsupported",
        "evidence": "",
        "note": f"deterministic: {note}",
    }


def _supported(value: str, allowed: set[str], source_text: str) -> bool:
    normalized = normalize_text(value)
    if not normalized:
        return True
    return normalized in allowed or normalized in source_text


def _number_issues(bullets: object, section: str, source_text: str) -> list[dict]:
    issues: list[dict] = []
    for bullet in _string_list(bullets):
        if not bullet:
            continue
        numbers = _NUMBER_RE.findall(normalize_text(bullet))
        missing: list[str] = []
        for number in numbers:
            if number not in source_text and number not in missing:
                missing.append(number)
        if missing:
            issues.append(
                _issue(
                    bullet,
                    section,
                    "numbers not found in original resume or supplements: "
                    + ", ".join(missing),
                )
            )
    return issues


def check_facts(optimized: dict, sources: FactSets, original_text: str) -> list[dict]:
    """Return deterministic ``unsupported`` issues for the optimized resume.

    Company / title / school / tech claims must appear in the collected source
    sets (or the combined source text); every number in a bullet must appear
    somewhere in the combined source text.
    """
    data = optimized if isinstance(optimized, dict) else {}
    if not isinstance(sources, FactSets):
        sources = FactSets()
    # The raw original text is the most forgiving source of truth: extraction
    # may have dropped a field that the current bullet legitimately quotes.
    source_text = sources.text + normalize_text(original_text)

    issues: list[dict] = []

    for entry in _mapping_list(data.get("experience")):
        for field_name, allowed, label in (
            ("company", sources.companies, "company"),
            ("title", sources.titles, "title"),
        ):
            value = entry.get(field_name)
            if isinstance(value, str) and value.strip() and not _supported(value, allowed, source_text):
                issues.append(
                    _issue(value, "experience", f"{label} '{value}' not found in original resume or supplements")
                )
        issues.extend(_number_issues(entry.get("bullets"), "experience", source_text))

    for project in _mapping_list(data.get("projects")):
        role = project.get("role")
        if isinstance(role, str) and role.strip() and not _supported(role, sources.titles, source_text):
            issues.append(
                _issue(role, "projects", f"role '{role}' not found in original resume or supplements")
            )
        for item in _string_list(project.get("tech")):
            if item.strip() and not _supported(item, sources.tech, source_text):
                issues.append(
                    _issue(item, "projects", f"tech '{item}' not found in original resume or supplements")
                )
        issues.extend(_number_issues(project.get("bullets"), "projects", source_text))

    for entry in _mapping_list(data.get("education")):
        school = entry.get("school")
        if isinstance(school, str) and school.strip() and not _supported(school, set(), source_text):
            issues.append(
                _issue(school, "education", f"school '{school}' not found in original resume or supplements")
            )
        issues.extend(_number_issues(entry.get("bullets"), "education", source_text))

    return issues


def check_role_inflation(original_text: str, optimized_text: str) -> list[dict]:
    """Flag weak→strong verb upgrades that the original never used."""
    original = normalize_text(original_text)
    optimized = normalize_text(optimized_text)
    issues: list[dict] = []
    for weak, strong in _ROLE_INFLATION_PAIRS:
        if strong in optimized and weak in original and strong not in original:
            issues.append(
                _issue(
                    strong,
                    "experience",
                    f"role inflation '{weak}' -> '{strong}' (original never says '{strong}')",
                )
            )
    return issues
