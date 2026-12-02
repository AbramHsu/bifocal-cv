"""Application-level errors that carry a stable code and HTTP status.

Routers and services raise :class:`AppError`; the handler registered in
``app.main`` renders it as ``{"error": {"code": ..., "message": ...}}`` so the
frontend always sees the same error envelope (never FastAPI's ``detail``).
"""

from __future__ import annotations


class AppError(Exception):
    def __init__(
        self,
        code: str,
        message: str,
        status: int = 422,
        issues: list | None = None,
    ) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.status = status
        self.issues = issues
