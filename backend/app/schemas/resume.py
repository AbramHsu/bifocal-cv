from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


class _Model(BaseModel):
    model_config = ConfigDict(extra="ignore")


class Basics(_Model):
    name: str = ""
    headline: str = ""
    email: str = ""
    phone: str = ""
    city: str = ""
    links: list[str] = Field(default_factory=list)


class SkillGroup(_Model):
    category: str = ""
    items: list[str] = Field(default_factory=list)


class Experience(_Model):
    company: str = ""
    title: str = ""
    start: str = ""
    end: str = ""
    location: str = ""
    bullets: list[str] = Field(default_factory=list)


class Project(_Model):
    name: str = ""
    role: str = ""
    start: str = ""
    end: str = ""
    bullets: list[str] = Field(default_factory=list)
    tech: list[str] = Field(default_factory=list)


class Education(_Model):
    school: str = ""
    degree: str = ""
    major: str = ""
    start: str = ""
    end: str = ""
    gpa: str | float | None = None


class ResumeJSON(_Model):
    basics: Basics = Field(default_factory=Basics)
    summary: str = ""
    skills: list[SkillGroup] = Field(default_factory=list)
    experience: list[Experience] = Field(default_factory=list)
    projects: list[Project] = Field(default_factory=list)
    education: list[Education] = Field(default_factory=list)
    certifications: list[str] = Field(default_factory=list)
    languages: list[str] = Field(default_factory=list)
    other: list[str] = Field(default_factory=list)


def _text(value: object) -> str:
    return value if isinstance(value, str) else ""


def _text_list(value: object) -> list[str]:
    if not isinstance(value, list):
        return []
    return [item for item in value if isinstance(item, str)]


def _mapping(value: object) -> dict:
    return value if isinstance(value, dict) else {}


def _gpa(value: object) -> str | float | None:
    if isinstance(value, bool):
        return None
    if isinstance(value, (str, int, float)):
        return value
    return None


def _basics(value: object) -> Basics:
    raw = _mapping(value)
    return Basics(
        name=_text(raw.get("name")),
        headline=_text(raw.get("headline")),
        email=_text(raw.get("email")),
        phone=_text(raw.get("phone")),
        city=_text(raw.get("city")),
        links=_text_list(raw.get("links")),
    )


def _skill(value: object) -> SkillGroup | None:
    if not isinstance(value, dict):
        return None
    return SkillGroup(
        category=_text(value.get("category")),
        items=_text_list(value.get("items")),
    )


def _experience(value: object) -> Experience | None:
    if not isinstance(value, dict):
        return None
    return Experience(
        company=_text(value.get("company")),
        title=_text(value.get("title")),
        start=_text(value.get("start")),
        end=_text(value.get("end")),
        location=_text(value.get("location")),
        bullets=_text_list(value.get("bullets")),
    )


def _project(value: object) -> Project | None:
    if not isinstance(value, dict):
        return None
    return Project(
        name=_text(value.get("name")),
        role=_text(value.get("role")),
        start=_text(value.get("start")),
        end=_text(value.get("end")),
        bullets=_text_list(value.get("bullets")),
        tech=_text_list(value.get("tech")),
    )


def _education(value: object) -> Education | None:
    if not isinstance(value, dict):
        return None
    return Education(
        school=_text(value.get("school")),
        degree=_text(value.get("degree")),
        major=_text(value.get("major")),
        start=_text(value.get("start")),
        end=_text(value.get("end")),
        gpa=_gpa(value.get("gpa")),
    )


def _objects(value: object, builder) -> list:
    if not isinstance(value, list):
        return []
    result = []
    for item in value:
        built = builder(item)
        if built is not None:
            result.append(built)
    return result


def normalize_resume(data: dict | None) -> ResumeJSON:
    """Coerce arbitrary LLM output into a well-formed :class:`ResumeJSON`.

    Missing keys, wrong container types and junk list entries are dropped or
    defaulted; this function never raises on malformed input.
    """
    raw = _mapping(data)
    return ResumeJSON(
        basics=_basics(raw.get("basics")),
        summary=_text(raw.get("summary")),
        skills=_objects(raw.get("skills"), _skill),
        experience=_objects(raw.get("experience"), _experience),
        projects=_objects(raw.get("projects"), _project),
        education=_objects(raw.get("education"), _education),
        certifications=_text_list(raw.get("certifications")),
        languages=_text_list(raw.get("languages")),
        other=_text_list(raw.get("other")),
    )
