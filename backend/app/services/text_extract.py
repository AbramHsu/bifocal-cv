"""Extract plain text from supported resume uploads (PDF, DOCX, TXT)."""

from __future__ import annotations

from pathlib import Path

import fitz
from docx import Document

SUPPORTED_SUFFIXES = {".pdf", ".docx", ".txt"}

_TXT_ENCODINGS = ("utf-8-sig", "gbk")


class TextExtractError(Exception):
    """Raised when an upload cannot be turned into plain text.

    ``code`` is one of ``no_text_layer``, ``unsupported_type`` or ``unreadable``.
    """

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message


def extract_text(path: Path) -> str:
    """Return the plain text content of a PDF, DOCX or TXT file."""
    path = Path(path)
    suffix = path.suffix.lower()
    if suffix not in SUPPORTED_SUFFIXES:
        raise TextExtractError(
            "unsupported_type",
            f"不支持的文件类型：{suffix or '（无扩展名）'}，仅支持 PDF、DOCX、TXT。",
        )
    if suffix == ".pdf":
        return _extract_pdf(path)
    if suffix == ".docx":
        return _extract_docx(path)
    return _extract_txt(path)


def _extract_pdf(path: Path) -> str:
    try:
        with fitz.open(path) as doc:
            text = "\n".join(page.get_text() for page in doc)
    except TextExtractError:
        raise
    except Exception as exc:
        raise TextExtractError("unreadable", f"PDF 文件无法解析：{exc}") from exc

    if not text.strip():
        raise TextExtractError(
            "no_text_layer",
            "PDF 中未检测到文本层，可能是扫描件或图片。请上传包含可复制文本的 PDF。",
        )
    return text


def _extract_docx(path: Path) -> str:
    try:
        doc = Document(str(path))
        parts = [paragraph.text for paragraph in doc.paragraphs]
        for table in doc.tables:
            for row in table.rows:
                for cell in row.cells:
                    parts.extend(paragraph.text for paragraph in cell.paragraphs)
    except Exception as exc:
        raise TextExtractError("unreadable", f"DOCX 文件无法解析：{exc}") from exc

    return "\n".join(part for part in parts if part.strip())


def _extract_txt(path: Path) -> str:
    try:
        raw = path.read_bytes()
    except OSError as exc:
        raise TextExtractError("unreadable", f"TXT 文件无法读取：{exc}") from exc

    for encoding in _TXT_ENCODINGS:
        try:
            return raw.decode(encoding)
        except UnicodeDecodeError:
            continue
    raise TextExtractError("unreadable", "TXT 文件编码无法识别，请使用 UTF-8 或 GBK 编码。")
