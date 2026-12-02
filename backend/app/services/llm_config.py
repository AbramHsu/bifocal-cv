from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.llm import LLMConfig
from app.models.entities import LlmConfigRecord


def resolve_llm_config(
    db: Session | None, settings: Settings | None = None
) -> LLMConfig:
    """Resolve the effective LLM config. A stored DB row overrides env settings."""
    settings = settings or get_settings()
    row = db.get(LlmConfigRecord, 1) if db is not None else None
    return LLMConfig(
        base_url=row.base_url if row else settings.llm_base_url,
        api_key=row.api_key if row else settings.llm_api_key,
        model=row.model if row else settings.llm_model,
        temperature=row.temperature if row else settings.llm_temperature,
        max_tokens=settings.llm_max_tokens,
    )
