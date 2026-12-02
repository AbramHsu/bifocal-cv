"""PDF rendering of the optimized resume via WeasyPrint.

WeasyPrint is imported inside :func:`render_pdf` on purpose. Its Python package
installs fine on Windows, but importing it fails unless Pango/GTK are present,
and that must not take the whole app down at import time: callers get a 503
``pdf_unavailable`` AppError and can fall back to the print-friendly HTML page.
"""

from __future__ import annotations

from pathlib import Path

from app.core.errors import AppError
from app.export.html_export import render_resume_html

PDF_UNAVAILABLE_MESSAGE = "PDF 依赖未安装，可用打印页或 Docker"
PDF_UNAVAILABLE_CODE = "pdf_unavailable"


def render_pdf(resume: dict, out_path: Path) -> None:
    """Render ``resume`` as an A4 PDF at ``out_path``.

    Raises :class:`AppError` with status 503 when WeasyPrint or its native
    libraries are unavailable, and for any failure while rendering the PDF;
    never silently substitutes another format.
    """
    html = render_resume_html(resume)
    try:
        import weasyprint
    except (ImportError, OSError):
        raise AppError(
            code=PDF_UNAVAILABLE_CODE,
            message=PDF_UNAVAILABLE_MESSAGE,
            status=503,
        ) from None
    try:
        weasyprint.HTML(string=html).write_pdf(str(out_path))
    except Exception as exc:
        # Native rendering can fail at runtime even when the import worked
        # (missing font config, GTK issue, unwritable path). Every such
        # failure is the same actionable 503, never a bare 500.
        try:
            out_path.unlink(missing_ok=True)
        except OSError:
            # A locked partial file must not mask the real failure.
            pass
        raise AppError(
            code=PDF_UNAVAILABLE_CODE,
            message=PDF_UNAVAILABLE_MESSAGE,
            status=503,
        ) from exc
