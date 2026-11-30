from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator


class StartSessionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    user_id: UUID
    agent_id: UUID


class DemoAgentMessageRequest(StartSessionRequest):
    message: str = Field(min_length=1, max_length=4000)

    @field_validator("message")
    @classmethod
    def require_nonempty_message(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("message must not be blank")
        return value
