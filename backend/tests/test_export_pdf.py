"""PDF export and the print-friendly HTML preview.

WeasyPrint imports fine as a module but needs Pango/GTK native libraries at
import time on some machines (Windows dev). ``find_spec`` alone cannot detect
that, so the PDF-only tests probe a real import and skip with a clear reason;
the HTML preview test always runs.
"""

import importlib.util
import sys
import types

import fitz
import pytest

from app.core.errors import AppError
from app.export.html_export import render_resume_html
from app.export.pdf_export import render_pdf
from tests.helpers import _checked_session, _rewritten_with_unsupported


def _weasyprint_usable() -> bool:
    if importlib.util.find_spec("weasyprint") is None:
        return False
    try:
        import weasyprint  # noqa: F401
    except Exception:  # noqa: BLE001 - ImportError or OSError from missing native libs
        return False
    return True


requires_weasyprint = pytest.mark.skipif(
    not _weasyprint_usable(),
    reason="weasyprint not installed or its native libraries (Pango/GTK) are unavailable",
)


def _resume() -> dict:
    return {
        "basics": {"name": "张三", "headline": "后端工程师"},
        "summary": "五年的后端经验",
        "skills": [],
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


@requires_weasyprint
def test_pdf_contains_chinese_text(tmp_path):
    out = tmp_path / "r.pdf"
    render_pdf(_resume(), out)
    doc = fitz.open(out)
    text = "".join(page.get_text() for page in doc)
    doc.close()
    assert "张三" in text and "A 公司" in text


def test_print_html_escapes_values():
    html = render_resume_html({"basics": {"name": "<script>alert(1)</script>"}})
    assert "<script>" not in html
    assert "&lt;script&gt;" in html


@pytest.mark.skipif(
    _weasyprint_usable(), reason="weasyprint works here, so it cannot be unavailable"
)
def test_pdf_unavailable_without_native_libraries(tmp_path):
    # Windows dev: the module exists but Pango/GTK are missing. The renderer
    # must raise the actionable AppError instead of crashing or writing HTML.
    out = tmp_path / "r.pdf"
    with pytest.raises(AppError) as excinfo:
        render_pdf(_resume(), out)
    assert excinfo.value.code == "pdf_unavailable"
    assert excinfo.value.status == 503
    assert not out.exists()


def test_print_html_renders_all_sections():
    resume = _resume()
    resume.update(
        {
            "skills": [{"category": "语言", "items": ["Python", "Go"]}],
            "projects": [
                {
                    "name": "订单系统",
                    "role": "负责人",
                    "start": "2021-01",
                    "end": "2022-06",
                    "tech": ["FastAPI"],
                    "bullets": ["峰值 QPS 2k"],
                }
            ],
            "education": [
                {
                    "school": "某大学",
                    "degree": "本科",
                    "major": "计算机",
                    "start": "2015-09",
                    "end": "2019-06",
                    "gpa": "3.8",
                }
            ],
            "certifications": ["CET-6"],
            "languages": ["英语"],
            "other": ["开源贡献"],
        }
    )
    html = render_resume_html(resume)
    for heading in (
        "个人简介",
        "技能",
        "工作经历",
        "项目经历",
        "教育背景",
        "证书",
        "其他",
    ):
        assert heading in html
    assert "Python" in html and "订单系统" in html and "CET-6" in html


def test_print_page_is_exempt_from_acknowledgment_gate(client, app):
    # Unacknowledged unsupported claims would block a download; the preview is
    # still rendered because it is not a download.
    sid = _rewritten_with_unsupported(client, app)
    response = client.get(f"/api/sessions/{sid}/resume/print")
    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]
    assert "张三" in response.text


def test_pdf_export_requires_acknowledgment(client, app):
    # The rewritten-but-unchecked fixture has no acknowledged fact check, so
    # the shared export gate must block the PDF exactly as it blocks DOCX.
    sid = _rewritten_with_unsupported(client, app)
    response = client.get(f"/api/sessions/{sid}/export?format=pdf")
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "fact_check_required"


@requires_weasyprint
def test_pdf_export_returns_pdf_file(client, app):
    sid = _checked_session(client, app)
    response = client.get(f"/api/sessions/{sid}/export?format=pdf")
    assert response.status_code == 200
    assert response.headers["content-type"] == "application/pdf"
    assert "filename*=UTF-8''" in response.headers["content-disposition"]
    assert response.content[:5] == b"%PDF-"
    doc = fitz.open(stream=response.content, filetype="pdf")
    text = "".join(page.get_text() for page in doc)
    doc.close()
    assert "张三" in text


def test_pdf_unavailable_is_reported_as_503(client, app, monkeypatch):
    def _unavailable(resume, out_path):
        raise AppError(
            code="pdf_unavailable",
            message="PDF 依赖未安装，可用打印页或 Docker",
            status=503,
        )

    monkeypatch.setattr("app.api.export.render_pdf", _unavailable)
    sid = _checked_session(client, app)
    response = client.get(f"/api/sessions/{sid}/export?format=pdf")
    assert response.status_code == 503
    assert response.json()["error"]["code"] == "pdf_unavailable"


def test_pdf_native_render_failure_is_reported_as_503(client, app, monkeypatch):
    # WeasyPrint can import cleanly and still fail at render time; even when
    # the real module is unavailable, the route must surface the same 503.
    class _BrokenHTML:
        def __init__(self, *args, **kwargs):
            pass

        def write_pdf(self, *args, **kwargs):
            raise RuntimeError("native rendering failed")

    fake_weasyprint = types.SimpleNamespace(HTML=_BrokenHTML)
    monkeypatch.setitem(sys.modules, "weasyprint", fake_weasyprint)

    sid = _checked_session(client, app)
    response = client.get(f"/api/sessions/{sid}/export?format=pdf")

    assert response.status_code == 503
    assert response.json()["error"]["code"] == "pdf_unavailable"
