"""ATS-friendly DOCX rendering of the optimized resume.

The document is deliberately plain so applicant tracking systems can parse it:

* one column, built-in Title / Heading 1 / List Bullet styles, no tables,
  text boxes, extra sections, or images;
* sections always appear in a fixed order and empty sections are omitted;
* every string is read from the resume dict -- the renderer never invents a
  value and never fills a missing field with placeholder text.

Microsoft YaHei is set both as the Latin font and as the East Asian font
(``w:eastAsia``) so Chinese renders correctly in Word and LibreOffice.
"""

from __future__ import annotations

from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.shared import Pt, RGBColor

FONT_NAME = "微软雅黑"
BODY_FONT_SIZE = Pt(10.5)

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


def _set_east_asian(element) -> None:
    """Write ``w:eastAsia`` onto a run or style so CJK text uses our font."""
    rpr = element.get_or_add_rPr()
    rfonts = rpr.get_or_add_rFonts()
    rfonts.set(qn("w:eastAsia"), FONT_NAME)


def _set_style_font(style) -> None:
    style.font.name = FONT_NAME
    _set_east_asian(style.element)


def _set_run_font(run) -> None:
    run.font.name = FONT_NAME
    _set_east_asian(run._element)


def _configure_styles(document) -> None:
    normal = document.styles["Normal"]
    _set_style_font(normal)
    normal.font.size = BODY_FONT_SIZE
    for style_name in ("Title", "Heading 1", "List Bullet"):
        try:
            _set_style_font(document.styles[style_name])
        except KeyError:  # pragma: no cover - default template always has these
            continue


def _add_text(paragraph, text: str, *, bold: bool = False) -> None:
    run = paragraph.add_run(text)
    run.bold = bold
    _set_run_font(run)


def _add_heading(document, text: str) -> None:
    paragraph = document.add_heading(text, level=1)
    for run in paragraph.runs:
        _set_run_font(run)
        run.font.color.rgb = RGBColor(0, 0, 0)
    paragraph.paragraph_format.space_before = Pt(12)
    paragraph.paragraph_format.space_after = Pt(4)


def _add_bullet(document, text: str) -> None:
    paragraph = document.add_paragraph(style="List Bullet")
    _add_text(paragraph, text)


def _date_range(start: str, end: str) -> str:
    if start and end:
        return f"{start} - {end}"
    return start or end


def _joined(parts) -> str:
    return " | ".join(part for part in parts if part)


def _bold_line(document, text: str, *, space_before: int = 6) -> None:
    paragraph = document.add_paragraph()
    paragraph.paragraph_format.space_before = Pt(space_before)
    _add_text(paragraph, text, bold=True)


def _render_header(document, resume: dict) -> None:
    basics = _mapping(resume.get("basics"))

    name = _text(basics.get("name"))
    if name:
        paragraph = document.add_paragraph(name, style="Title")
        paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        for run in paragraph.runs:
            _set_run_font(run)

    headline = _text(basics.get("headline"))
    if headline:
        paragraph = document.add_paragraph()
        paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        _add_text(paragraph, headline)

    contact_parts = [
        _text(basics.get(key)) for key in ("email", "phone", "city")
    ]
    contact_parts.extend(_text_list(basics.get("links")))
    contact = _joined(contact_parts)
    if contact:
        paragraph = document.add_paragraph()
        paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        _add_text(paragraph, contact)


def _render_summary(document, resume: dict) -> None:
    summary = _text(resume.get("summary"))
    if not summary:
        return
    _add_heading(document, SUMMARY_HEADING)
    paragraph = document.add_paragraph()
    _add_text(paragraph, summary)


def _render_skills(document, resume: dict) -> None:
    groups: list[tuple[str, list[str]]] = []
    skills = resume.get("skills")
    if isinstance(skills, list):
        for group in skills:
            group = _mapping(group)
            category = _text(group.get("category"))
            items = _text_list(group.get("items"))
            if items:
                groups.append((category, items))
    if not groups:
        return

    _add_heading(document, SKILLS_HEADING)
    for category, items in groups:
        paragraph = document.add_paragraph()
        if category:
            _add_text(paragraph, f"{category}：", bold=True)
        _add_text(paragraph, "、".join(items))


def _render_experience(document, resume: dict) -> None:
    entries = []
    experience = resume.get("experience")
    if isinstance(experience, list):
        for entry in experience:
            entry = _mapping(entry)
            company = _text(entry.get("company"))
            title = _text(entry.get("title"))
            heading = " — ".join(part for part in (company, title) if part)
            dates = _date_range(_text(entry.get("start")), _text(entry.get("end")))
            meta = _joined([dates, _text(entry.get("location"))])
            bullets = _text_list(entry.get("bullets"))
            if heading or meta or bullets:
                entries.append((heading, meta, bullets))
    if not entries:
        return

    _add_heading(document, EXPERIENCE_HEADING)
    for heading, meta, bullets in entries:
        if heading:
            _bold_line(document, heading)
        if meta:
            paragraph = document.add_paragraph()
            _add_text(paragraph, meta)
        for bullet in bullets:
            _add_bullet(document, bullet)


def _render_projects(document, resume: dict) -> None:
    entries = []
    projects = resume.get("projects")
    if isinstance(projects, list):
        for entry in projects:
            entry = _mapping(entry)
            name = _text(entry.get("name"))
            role = _text(entry.get("role"))
            heading = " — ".join(part for part in (name, role) if part)
            dates = _date_range(_text(entry.get("start")), _text(entry.get("end")))
            tech = _text_list(entry.get("tech"))
            tech_line = f"技术栈：{'、'.join(tech)}" if tech else ""
            meta = _joined([dates, tech_line])
            bullets = _text_list(entry.get("bullets"))
            if heading or meta or bullets:
                entries.append((heading, meta, bullets))
    if not entries:
        return

    _add_heading(document, PROJECTS_HEADING)
    for heading, meta, bullets in entries:
        if heading:
            _bold_line(document, heading)
        if meta:
            paragraph = document.add_paragraph()
            _add_text(paragraph, meta)
        for bullet in bullets:
            _add_bullet(document, bullet)


def _gpa_text(value: object) -> str:
    if isinstance(value, bool) or not isinstance(value, (str, int, float)):
        return ""
    text = str(value).strip()
    return f"GPA：{text}" if text else ""


def _render_education(document, resume: dict) -> None:
    entries = []
    education = resume.get("education")
    if isinstance(education, list):
        for entry in education:
            entry = _mapping(entry)
            school = _text(entry.get("school"))
            degree = _text(entry.get("degree"))
            heading = " — ".join(part for part in (school, degree) if part)
            dates = _date_range(_text(entry.get("start")), _text(entry.get("end")))
            meta = _joined(
                [
                    _text(entry.get("major")),
                    dates,
                    _gpa_text(entry.get("gpa")),
                ]
            )
            if heading or meta:
                entries.append((heading, meta))
    if not entries:
        return

    _add_heading(document, EDUCATION_HEADING)
    for heading, meta in entries:
        if heading:
            _bold_line(document, heading)
        if meta:
            paragraph = document.add_paragraph()
            _add_text(paragraph, meta)


def _render_list_section(document, heading: str, items: list[str]) -> None:
    if not items:
        return
    _add_heading(document, heading)
    for item in items:
        _add_bullet(document, item)


def render_docx(resume: dict, out_path: Path) -> None:
    """Render ``resume`` as an ATS-friendly single-column DOCX at ``out_path``."""
    resume = _mapping(resume)
    document = Document()
    _configure_styles(document)

    _render_header(document, resume)
    _render_summary(document, resume)
    _render_skills(document, resume)
    _render_experience(document, resume)
    _render_projects(document, resume)
    _render_education(document, resume)
    _render_list_section(
        document, CERTIFICATIONS_HEADING, _text_list(resume.get("certifications"))
    )
    # The schema keeps languages separate from `other`; both are free-form
    # list sections, so they share the final "其他" block in the fixed order.
    _render_list_section(
        document,
        OTHER_HEADING,
        _text_list(resume.get("languages")) + _text_list(resume.get("other")),
    )

    document.save(str(out_path))
