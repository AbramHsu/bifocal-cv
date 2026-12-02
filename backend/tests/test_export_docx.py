"""DOCX export: ATS-friendly rendering, safe filenames, and the server gate."""

from docx import Document

from app.export.docx_export import render_docx
from app.export.naming import export_filename
from tests.helpers import _rewritten_with_unsupported


def test_docx_contains_core_content(tmp_path):
    resume = {
        "basics": {"name": "张三", "headline": "后端工程师"},
        "summary": "五年的后端经验",
        "skills": [{"category": "语言", "items": ["Python"]}],
        "experience": [
            {
                "company": "A 公司",
                "title": "工程师",
                "start": "2020-01",
                "end": "2023-01",
                "bullets": ["做了订单系统"],
            }
        ],
        "projects": [],
        "education": [],
        "certifications": [],
        "languages": [],
        "other": [],
    }
    out = tmp_path / "r.docx"
    render_docx(resume, out)
    text = "\n".join(p.text for p in Document(out).paragraphs)
    assert "张三" in text and "A 公司" in text and "订单系统" in text


def test_export_filename_is_safe():
    assert export_filename("张/三", "后端:工程师", "docx") == "张三-后端工程师-简历.docx"


def test_export_filename_omits_empty_title():
    # The JD title may be absent; the 简历 suffix must appear exactly once.
    assert export_filename("张三", "", "docx") == "张三-简历.docx"
    assert export_filename("张三", "   ", "pdf") == "张三-简历.pdf"


def test_export_requires_acknowledgment(client, app):
    sid = _rewritten_with_unsupported(client, app)
    response = client.get(f"/api/sessions/{sid}/export?format=docx")
    assert response.status_code == 409
