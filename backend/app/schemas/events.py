from datetime import datetime
from enum import Enum
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class EventType(str, Enum):
    SESSION_STARTED = "SESSION_STARTED"
    PROMPT_SENT = "PROMPT_SENT"
    AGENT_STARTED = "AGENT_STARTED"
    LLM_REQUEST = "LLM_REQUEST"
    TOOL_CALLED = "TOOL_CALLED"
    AGENT_RESPONSE = "AGENT_RESPONSE"
    AGENT_COMPLETED = "AGENT_COMPLETED"
    USER_FOLLOWUP = "USER_FOLLOWUP"
    SESSION_ENDED = "SESSION_ENDED"


class ActivityEventCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    organization_id: UUID
    user_id: UUID
    agent_id: UUID
    session_id: UUID
    event_type: EventType
    occurred_at: datetime
    metadata: dict[str, Any] = Field(default_factory=dict)

    @model_validator(mode="after")
    def reject_conversation_content(self) -> "ActivityEventCreate":
        forbidden_keys = {"prompt", "response", "content", "message", "text", "input", "output"}

        def contains_conversation_content(value: Any) -> bool:
            if isinstance(value, dict):
                return any(
                    key.casefold() in forbidden_keys or contains_conversation_content(item)
                    for key, item in value.items()
                )
            if isinstance(value, list):
                return any(contains_conversation_content(item) for item in value)
            return False

        if contains_conversation_content(self.metadata):
            raise ValueError("metadata must not contain prompt or response content")
        return self

    @field_validator("occurred_at")
    @classmethod
    def require_timezone(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("occurred_at must include a timezone")
        return value
