from pydantic import BaseModel, ConfigDict, Field, model_validator


class StatusRuleConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    active_threshold_minutes: int = Field(default=1, gt=0)
    recent_idle_threshold_minutes: int = Field(default=2, gt=0)
    long_idle_alert_minutes: int = Field(default=3, gt=0)

    @model_validator(mode="after")
    def validate_threshold_order(self) -> "StatusRuleConfig":
        if self.recent_idle_threshold_minutes <= self.active_threshold_minutes:
            raise ValueError(
                "recent_idle_threshold_minutes must be greater than "
                "active_threshold_minutes"
            )
        if self.long_idle_alert_minutes <= self.recent_idle_threshold_minutes:
            raise ValueError(
                "long_idle_alert_minutes must be greater than "
                "recent_idle_threshold_minutes"
            )
        return self
