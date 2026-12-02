"""Print-friendly HTML rendering of the optimized resume.

The HTML mirrors the DOCX layout section for section so the preview, the PDF,
and the Word file show the same content in the same order. Values are passed
through Jinja's autoescaping, so resume text can never inject markup.

Kept import-light on purpose: WeasyPrint is imported only by
:mod:`app.export.pdf_export`, never here, so the print preview works on
machines without Pango/GTK.
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from jinja2 import Environment, FileSystemLoader

TEMPLATE_DIR = Path(__file__).with_name("templates")
TEMPLATE_NAME = "resume.html"

# Same headings and order as app/export/docx_export.py.
SUMMARY_HEADING = "个人简介"
SKILLS_HEADING = "技能"
EXPERIENCE_HEADING = "工作经历"
PROJECTS_HEADING = "项目经历"
EDUCATION_HEADING = "教育背景"
CERTIFICATIONS_HEADING = "证书"
OTHER_HEADING = "其他"


def _text(value: object) -> str:
    return value.strip() if isinstance(value, str) else ""


def _mapping(value: object) -> dict:
    return value if isinstance(value, dict) else {}


def _text_list(value: object) -> list[str]:
    if not isinstance(value, list):
        return []
    return [item.strip() for item in value if isinstance(item, str) and item.strip()]


def _date_range(start: str, end: str) -> str:
    if start and end:
        return f"{start} - {end}"
    return start or end


def _joined(parts) -> str:
    return " | ".join(part for part in parts if part)


def _gpa_text(value: object) -> str:
    if isinstance(value, bool) or not isinstance(value, (str, int, float)):
        return ""
    text = str(value).strip()
    return f"GPA：{text}" if text else ""


def _header_view(resume: dict) -> dict:
    basics = _mapping(resume.get("basics"))
    contact_parts = [_text(basics.get(key)) for key in ("email", "phone", "city")]
    contact_parts.extend(_text_list(basics.get("links")))
    return {
        "name": _text(basics.get("name")),
        "headline": _text(basics.get("headline")),
        "contact": _joined(contact_parts),
    }


def _skills_section(resume: dict) -> dict | None:
    groups: list[dict] = []
    skills = resume.get("skills")
    if isinstance(skills, list):
        for group in skills:
            group = _mapping(group)
            items = _text_list(group.get("items"))
            if items:
                groups.append(
                    {"category": _text(group.get("category")), "items": items}
                )
    if not groups:
        return None
    return {"heading": SKILLS_HEADING, "kind": "groups", "groups": groups}


def _entries_section(
    heading: str, raw: object, build_entry
) -> dict | None:
    entries = []
    if isinstance(raw, list):
        for item in raw:
            entry = build_entry(_mapping(item))
            if entry is not None:
                entries.append(entry)
    if not entries:
        return None
    return {"heading": heading, "kind": "entries", "entries": entries}


def _experience_entry(entry: dict) -> dict | None:
    heading = " — ".join(
        part
        for part in (_text(entry.get("company")), _text(entry.get("title")))
        if part
    )
    dates = _date_range(_text(entry.get("start")), _text(entry.get("end")))
    meta = _joined([dates, _text(entry.get("location"))])
    bullets = _text_list(entry.get("bullets"))
    if not (heading or meta or bullets):
        return None
    return {"heading": heading, "meta": meta, "bullets": bullets}


def _project_entry(entry: dict) -> dict | None:
    heading = " — ".join(
        part
        for part in (_text(entry.get("name")), _text(entry.get("role")))
        if part
    )
    dates = _date_range(_text(entry.get("start")), _text(entry.get("end")))
    tech = _text_list(entry.get("tech"))
    tech_line = f"技术栈：{'、'.join(tech)}" if tech else ""
    meta = _joined([dates, tech_line])
    bullets = _text_list(entry.get("bullets"))
    if not (heading or meta or bullets):
        return None
    return {"heading": heading, "meta": meta, "bullets": bullets}


def _education_entry(entry: dict) -> dict | None:
    heading = " — ".join(
        part
        for part in (_text(entry.get("school")), _text(entry.get("degree")))
        if part
    )
    dates = _date_range(_text(entry.get("start")), _text(entry.get("end")))
    meta = _joined(
        [_text(entry.get("major")), dates, _gpa_text(entry.get("gpa"))]
    )
    if not (heading or meta):
        return None
    return {"heading": heading, "meta": meta, "bullets": []}


def _sections_view(resume: dict) -> list[dict]:
    """Sections in the DOCX order; empty sections are omitted."""
    sections: list[dict] = []

    summary = _text(resume.get("summary"))
    if summary:
        sections.append(
            {"heading": SUMMARY_HEADING, "kind": "paragraph", "text": summary}
        )

    for section in (
        _skills_section(resume),
        _entries_section(
            EXPERIENCE_HEADING, resume.get("experience"), _experience_entry
        ),
        _entries_section(PROJECTS_HEADING, resume.get("projects"), _project_entry),
        _entries_section(EDUCATION_HEADING, resume.get("education"), _education_entry),
    ):
        if section is not None:
            sections.append(section)

    certifications = _text_list(resume.get("certifications"))
    if certifications:
        sections.append(
            {
                "heading": CERTIFICATIONS_HEADING,
                "kind": "list",
                "items": certifications,
            }
        )

    # Mirrors the DOCX renderer: languages and free-form "other" share 其他.
    other = _text_list(resume.get("languages")) + _text_list(resume.get("other"))
    if other:
        sections.append({"heading": OTHER_HEADING, "kind": "list", "items": other})

    return sections


@lru_cache(maxsize=1)
def _environment() -> Environment:
    return Environment(
        loader=FileSystemLoader(str(TEMPLATE_DIR)),
        autoescape=True,
        trim_blocks=True,
        lstrip_blocks=True,
    )


def render_resume_html(resume: dict) -> str:
    """Render ``resume`` as a self-contained, print-friendly HTML page."""
    resume = _mapping(resume)
    template = _environment().get_template(TEMPLATE_NAME)
    return template.render(
        header=_header_view(resume),
        sections=_sections_view(resume),
    )
