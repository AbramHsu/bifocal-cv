from sqlalchemy.orm import Session

from app.core.llm import LLMCall
from app.models.entities import LlmCallRecord


def record_call(db: Session, call: LLMCall) -> None:
    """Queue a usage row. The caller commits at the end of its request."""
    db.add(
        LlmCallRecord(
            session_id=call.session_id,
            stage=call.stage,
            prompt_name=call.prompt_name,
            prompt_version=call.prompt_version,
            model=call.model,
            prompt_tokens=call.prompt_tokens,
            completion_tokens=call.completion_tokens,
            latency_ms=call.latency_ms,
            error=call.error,
        )
    )
