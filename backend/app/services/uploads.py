"""Upload validation and storage helpers."""

from __future__ import annotations

import re
import uuid
from pathlib import Path

from fastapi import UploadFile

from app.core.config import get_settings
from app.services.text_extract import SUPPORTED_SUFFIXES

_CHUNK_SIZE = 64 * 1024
_UNSAFE_CHARS = re.compile(r'[<>:"/\\|?*\x00-\x1f\x7f]')


def safe_filename(name: str) -> str:
    """Strip path components and characters unsafe for file names."""
    base = Path(name.replace("\\", "/")).name
    cleaned = _UNSAFE_CHARS.sub("", base).strip(" .")
    return cleaned or "upload"


def validate_upload(filename: str, size: int, head: bytes, max_bytes: int) -> str:
    """Validate an upload's type, size and magic bytes; return its suffix."""
    suffix = Path(filename).suffix.lower()
    if suffix not in SUPPORTED_SUFFIXES:
        raise ValueError("不支持的文件类型，仅支持 PDF、DOCX、TXT。")
    if size > max_bytes:
        raise ValueError(f"文件大小超过上限（{max_bytes} 字节）。")
    if suffix == ".pdf" and not head.startswith(b"%PDF-"):
        raise ValueError("文件内容不是有效的 PDF，扩展名与内容不匹配。")
    if suffix == ".docx" and not head.startswith(b"PK\x03\x04"):
        raise ValueError("文件内容不是有效的 DOCX，扩展名与内容不匹配。")
    return suffix


def save_upload(
    upload: UploadFile, dest_dir: Path, max_bytes: int | None = None
) -> Path:
    """Stream an upload to ``dest_dir`` under a random name and validate it."""
    if max_bytes is None:
        max_bytes = get_settings().max_upload_bytes

    original = safe_filename(upload.filename or "")
    suffix = Path(original).suffix.lower()
    if suffix not in SUPPORTED_SUFFIXES:
        raise ValueError("不支持的文件类型，仅支持 PDF、DOCX、TXT。")

    dest_dir = Path(dest_dir)
    dest_dir.mkdir(parents=True, exist_ok=True)
    dest = dest_dir / f"{uuid.uuid4().hex}{suffix}"

    total = 0
    head = b""
    try:
        upload.file.seek(0)
        with dest.open("wb") as out:
            while True:
                chunk = upload.file.read(_CHUNK_SIZE)
                if not chunk:
                    break
                total += len(chunk)
                if total > max_bytes:
                    raise ValueError(f"文件大小超过上限（{max_bytes} 字节）。")
                if len(head) < 8:
                    head += chunk[: 8 - len(head)]
                out.write(chunk)
        validate_upload(original, total, head, max_bytes)
    except Exception:
        dest.unlink(missing_ok=True)
        raise
    return dest
