from datetime import UTC, datetime
from enum import Enum

from pydantic import BaseModel, ConfigDict, field_serializer


class SessionStatus(str, Enum):
    created = "created"
    resume_ready = "resume_ready"
    jd_ready = "jd_ready"
    context_ready = "context_ready"
    analyzed = "analyzed"
    supplemented = "supplemented"
    rewritten = "rewritten"
    checked = "checked"
    prepped = "prepped"


class SessionCreate(BaseModel):
    title: str = ""


class SessionSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    title: str
    status: SessionStatus
    input_revision: int
    created_at: datetime
    updated_at: datetime

    @field_serializer("created_at", "updated_at")
    def _serialize_timestamp(self, value: datetime) -> str:
        if value.tzinfo is None:
            value = value.replace(tzinfo=UTC)
        return value.astimezone(UTC).isoformat()
