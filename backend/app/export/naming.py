"""Filename construction for exported resumes.

Filenames end up in a ``Content-Disposition`` header and on the user's disk, so
both the name and the JD title are stripped of path separators, characters
Windows forbids, and control characters. Empty parts fall back to ``resume`` so
the filename is always well formed.
"""

from __future__ import annotations

import re

# <>:"/\|?* are invalid on Windows and dangerous in a header; \x00-\x1f and
# \x7f are control characters.
_INVALID_FILENAME_CHARS = re.compile(r'[<>:"/\\|?*\x00-\x1f\x7f]')
_WHITESPACE = re.compile(r"\s+")

_FALLBACK = "resume"


def _clean_text(value: object) -> str:
    text = value if isinstance(value, str) else ""
    text = _INVALID_FILENAME_CHARS.sub("", text)
    # Collapse runs of whitespace (including newlines/tabs) and trim the edges.
    return _WHITESPACE.sub(" ", text).strip()


def _clean_part(value: object) -> str:
    return _clean_text(value) or _FALLBACK


def export_filename(name: str, title: str, ext: str) -> str:
    """Return ``{name}-{title}-简历.{ext}`` with both parts made filename-safe.

    An empty title is omitted instead of being replaced by ``简历``, so the
    suffix is never duplicated (``张三-简历.docx``, not ``张三-简历-简历.docx``).
    """
    safe_name = _clean_part(name)
    safe_title = _clean_text(title)
    safe_ext = _INVALID_FILENAME_CHARS.sub("", ext if isinstance(ext, str) else "")
    safe_ext = safe_ext.strip() or "docx"
    stem = f"{safe_name}-{safe_title}" if safe_title else safe_name
    return f"{stem}-简历.{safe_ext}"
