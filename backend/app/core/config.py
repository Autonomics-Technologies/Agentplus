from pathlib import Path
from typing import Self

from pydantic import field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import make_url
from sqlalchemy.exc import ArgumentError


class Settings(BaseSettings):
    cors_origins: list[str] = ["http://localhost:3000"]
    database_url: str | None = None
    active_threshold_minutes: int = 1
    recent_idle_threshold_minutes: int = 2
    long_idle_alert_minutes: int = 3
    activity_window_minutes: int = 5

    model_config = SettingsConfigDict(
        env_file=Path(__file__).resolve().parents[2] / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @field_validator("database_url", mode="before")
    @classmethod
    def normalize_empty_database_url(cls, value: object) -> object:
        return None if value == "" else value

    @field_validator("database_url")
    @classmethod
    def require_postgresql(cls, value: str | None) -> str | None:
        if value is not None:
            try:
                url = make_url(value)
            except (ArgumentError, ValueError) as error:
                raise ValueError("DATABASE_URL must be a valid PostgreSQL URL") from error
            if url.get_backend_name() != "postgresql":
                raise ValueError("DATABASE_URL must use PostgreSQL")
            if url.drivername not in {"postgresql", "postgresql+psycopg2"}:
                raise ValueError("DATABASE_URL must use the psycopg2 driver")
        return value

    @model_validator(mode="after")
    def validate_activity_thresholds(self) -> Self:
        if self.active_threshold_minutes <= 0:
            raise ValueError("ACTIVE_THRESHOLD_MINUTES must be positive")
        if self.recent_idle_threshold_minutes <= self.active_threshold_minutes:
            raise ValueError(
                "RECENT_IDLE_THRESHOLD_MINUTES must exceed ACTIVE_THRESHOLD_MINUTES"
            )
        if self.long_idle_alert_minutes <= self.recent_idle_threshold_minutes:
            raise ValueError(
                "LONG_IDLE_ALERT_MINUTES must exceed RECENT_IDLE_THRESHOLD_MINUTES"
            )
        if self.activity_window_minutes <= 0:
            raise ValueError("ACTIVITY_WINDOW_MINUTES must be positive")
        return self

    def require_database_url(self) -> str:
        if self.database_url is None:
            raise RuntimeError("DATABASE_URL must be configured to use the database")
        return self.database_url


settings = Settings()
