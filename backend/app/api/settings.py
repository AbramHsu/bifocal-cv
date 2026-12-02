from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.api.deps import get_llm
from app.core.db import get_db
from app.core.llm import LLMClient, LLMConfig, LLMError
from app.models.entities import LlmConfigRecord
from app.services.llm_config import resolve_llm_config

router = APIRouter(prefix="/api/settings", tags=["settings"])


class LlmSettingsUpdate(BaseModel):
    base_url: str = ""
    api_key: str = ""
    model: str = ""
    temperature: float = 0.2


def _masked(key: str) -> str:
    return "***" + key[-4:] if key else ""


def _serialize(config: LLMConfig) -> dict:
    return {
        "base_url": config.base_url,
        "model": config.model,
        "temperature": config.temperature,
        "api_key_set": bool(config.api_key),
        "api_key_masked": _masked(config.api_key),
    }


@router.get("/llm")
def read_llm_settings(request: Request, db: Session = Depends(get_db)) -> dict:
    return _serialize(resolve_llm_config(db, request.app.state.settings))


@router.put("/llm")
def update_llm_settings(
    payload: LlmSettingsUpdate, request: Request, db: Session = Depends(get_db)
) -> dict:
    row = db.get(LlmConfigRecord, 1)
    if row is None:
        row = LlmConfigRecord(id=1)
        db.add(row)
    row.base_url = payload.base_url
    row.api_key = payload.api_key
    row.model = payload.model
    row.temperature = payload.temperature
    db.commit()
    return _serialize(resolve_llm_config(db, request.app.state.settings))


def _short_reason(exc: Exception) -> str:
    text = str(exc).strip()
    reason = text.splitlines()[0][:200] if text else exc.__class__.__name__
    return reason or "未知错误"


@router.post("/llm/test")
def test_llm_connection(llm: LLMClient = Depends(get_llm)) -> dict:
    try:
        model, latency_ms = llm.test_connection()
    except LLMError:
        raise
    except Exception as exc:
        # Raw client/network errors must use the same error envelope as the
        # rest of the app, with an actionable message for the settings page.
        raise LLMError(
            "llm_request_failed",
            f"连接模型失败：{_short_reason(exc)}，请检查 base URL / key / 网络",
        ) from exc
    return {"ok": True, "model": model, "latency_ms": int(latency_ms)}
