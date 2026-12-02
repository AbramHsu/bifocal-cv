from fastapi import Depends, Request
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.errors import AppError
from app.core.llm import LLMClient
from app.services.llm_config import resolve_llm_config
from app.services.session_store import get_session
from app.services.usage import record_call


def get_session_or_404(session_id: str, db: Session = Depends(get_db)):
    try:
        return get_session(db, session_id)
    except LookupError:
        raise AppError(code="not_found", message="会话不存在", status=404)


def get_llm(request: Request, db: Session = Depends(get_db)) -> LLMClient:
    if request.app.state.settings.fake_llm:
        # Development-only escape hatch (FAKE_LLM=1). The tests package is
        # absent in production, so never fall back to a real client silently.
        try:
            from tests.fake_llm import FakeLLM
        except ImportError as exc:
            raise RuntimeError(
                "FAKE_LLM is enabled but tests.fake_llm is unavailable. "
                "FAKE_LLM is a development-only flag; unset FAKE_LLM=1 "
                "outside of development."
            ) from exc
        return FakeLLM({})
    return LLMClient(
        resolve_llm_config(db, request.app.state.settings),
        on_call=lambda call: record_call(db, call),
    )
