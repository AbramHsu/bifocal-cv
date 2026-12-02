"""Schemas for the JD analysis surfaced to the user.

The LLM output is coerced into this shape by :func:`normalize_jd`, and the same
function normalizes the user-edited payload sent back to ``PUT .../jd``. It
never raises on malformed input: missing keys default, junk list entries are
dropped, and requirement IDs are assigned deterministically by position.
"""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


class _Model(BaseModel):
    model_config = ConfigDict(extra="ignore")


class Responsibility(_Model):
    text: str = ""
    basis: str = "explicit"


class RequirementItem(_Model):
    id: str = ""
    text: str = ""
    category: str = "skill"
    basis: str = "explicit"


class HardConstraint(_Model):
    id: str = ""
    text: str = ""
    type: str = "other"
    basis: str = "explicit"


class Signal(_Model):
    text: str = ""
    basis: str = "explicit"
    confidence: str = "medium"


class JdAnalysis(_Model):
    title: str = ""
    company: str = ""
    seniority: str = ""
    domain: str = ""
    responsibilities: list[Responsibility] = Field(default_factory=list)
    must_have: list[RequirementItem] = Field(default_factory=list)
    nice_to_have: list[RequirementItem] = Field(default_factory=list)
    hard_constraints: list[HardConstraint] = Field(default_factory=list)
    keywords: list[str] = Field(default_factory=list)
    signals: list[Signal] = Field(default_factory=list)


def _mapping(value: object) -> dict:
    return value if isinstance(value, dict) else {}


def _dicts(value: object) -> list[dict]:
    if not isinstance(value, list):
        return []
    return [dict(item) for item in value if isinstance(item, dict)]


def _text(value: object) -> str:
    return value if isinstance(value, str) else ""


def _text_list(value: object) -> list[str]:
    if not isinstance(value, list):
        return []
    return [item for item in value if isinstance(item, str)]


def _option(value: object, default: str) -> str:
    if isinstance(value, str) and value.strip():
        return value
    return default


def _basis(value: object) -> str:
    # Only "inferred" is preserved; everything else is treated as explicit.
    if isinstance(value, str) and value.strip().lower() == "inferred":
        return "inferred"
    return "explicit"


def _assign_ids(items: list[dict], prefix: str) -> None:
    """Give every item a stable ID derived from its position.

    IDs supplied by the LLM (or the user) are kept when they are present and
    unique; missing or duplicate IDs fall back to ``m1``/``n1``/``h1`` plus the
    item's position. A positional fallback that is already taken (for example
    because another item legitimately supplied it) gains a numeric suffix so
    the result is still unique.
    """
    used: set[str] = set()
    for position, item in enumerate(items, start=1):
        provided = item.get("id")
        if isinstance(provided, str) and provided.strip() and provided not in used:
            chosen = provided
        else:
            chosen = f"{prefix}{position}"
            suffix = 2
            while chosen in used:
                chosen = f"{prefix}{position}-{suffix}"
                suffix += 1
        item["id"] = chosen
        used.add(chosen)


def _requirement(item: dict, default_category: str) -> RequirementItem:
    return RequirementItem(
        id=item["id"],
        text=_text(item.get("text")),
        category=_option(item.get("category"), default_category),
        basis=_basis(item.get("basis")),
    )


def _hard_constraint(item: dict) -> HardConstraint:
    return HardConstraint(
        id=item["id"],
        text=_text(item.get("text")),
        type=_option(item.get("type"), "other"),
        basis=_basis(item.get("basis")),
    )


def normalize_jd(data: dict | None) -> JdAnalysis:
    """Coerce arbitrary LLM/user output into a well-formed :class:`JdAnalysis`."""
    raw = _mapping(data)

    must_have = _dicts(raw.get("must_have"))
    nice_to_have = _dicts(raw.get("nice_to_have"))
    hard_constraints = _dicts(raw.get("hard_constraints"))
    _assign_ids(must_have, "m")
    _assign_ids(nice_to_have, "n")
    _assign_ids(hard_constraints, "h")

    return JdAnalysis(
        title=_text(raw.get("title")),
        company=_text(raw.get("company")),
        seniority=_text(raw.get("seniority")),
        domain=_text(raw.get("domain")),
        responsibilities=[
            Responsibility(
                text=_text(item.get("text")),
                basis=_basis(item.get("basis")),
            )
            for item in _dicts(raw.get("responsibilities"))
        ],
        must_have=[_requirement(item, "skill") for item in must_have],
        nice_to_have=[_requirement(item, "skill") for item in nice_to_have],
        hard_constraints=[_hard_constraint(item) for item in hard_constraints],
        keywords=_text_list(raw.get("keywords")),
        signals=[
            Signal(
                text=_text(item.get("text")),
                basis=_basis(item.get("basis")),
                confidence=_option(item.get("confidence"), "medium"),
            )
            for item in _dicts(raw.get("signals"))
        ],
    )
