from datetime import datetime, timedelta, timezone
from enum import Enum

from app.core.config import settings
from app.schemas.status_rule import StatusRuleConfig


class ActivityStatus(str, Enum):
    GREEN = "green"
    ORANGE = "orange"
    RED = "red"


def as_utc(value: datetime) -> datetime:
    if value.tzinfo is None or value.utcoffset() is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


def get_status_rule_config(
    active_threshold_minutes: int | None = None,
    recent_idle_threshold_minutes: int | None = None,
    long_idle_alert_minutes: int | None = None,
) -> StatusRuleConfig:
    return StatusRuleConfig(
        active_threshold_minutes=(
            settings.active_threshold_minutes
            if active_threshold_minutes is None
            else active_threshold_minutes
        ),
        recent_idle_threshold_minutes=(
            settings.recent_idle_threshold_minutes
            if recent_idle_threshold_minutes is None
            else recent_idle_threshold_minutes
        ),
        long_idle_alert_minutes=(
            settings.long_idle_alert_minutes
            if long_idle_alert_minutes is None
            else long_idle_alert_minutes
        ),
    )


def calculate_status(
    last_activity_at: datetime | None,
    now: datetime,
    thresholds: StatusRuleConfig,
    is_processing: bool = False,
) -> ActivityStatus:
    if is_processing:
        return ActivityStatus.GREEN
    if last_activity_at is None:
        return ActivityStatus.RED

    elapsed_seconds = max(0, (as_utc(now) - as_utc(last_activity_at)).total_seconds())
    if elapsed_seconds <= thresholds.active_threshold_minutes * 60:
        return ActivityStatus.GREEN
    if elapsed_seconds <= thresholds.recent_idle_threshold_minutes * 60:
        return ActivityStatus.ORANGE
    return ActivityStatus.RED


def event_activity_intervals(
    events_with_session_ends: list[tuple[datetime, datetime | None]],
    activity_window_minutes: int,
    range_start: datetime,
    range_end: datetime,
) -> list[tuple[datetime, datetime]]:
    start_bound = as_utc(range_start)
    end_bound = as_utc(range_end)
    window = timedelta(minutes=activity_window_minutes)
    intervals: list[tuple[datetime, datetime]] = []

    for occurred_at, session_end in events_with_session_ends:
        event_time = as_utc(occurred_at)
        event_end = min(
            event_time + window,
            as_utc(session_end) if session_end is not None else end_bound,
            end_bound,
        )
        interval_start = max(event_time, start_bound)
        if event_end > interval_start:
            intervals.append((interval_start, event_end))

    return merge_intervals(intervals)


def session_intervals(
    sessions: list[tuple[datetime, datetime | None]],
    range_start: datetime,
    range_end: datetime,
) -> list[tuple[datetime, datetime]]:
    start_bound = as_utc(range_start)
    end_bound = as_utc(range_end)
    intervals: list[tuple[datetime, datetime]] = []

    for started_at, ended_at in sessions:
        interval_start = max(as_utc(started_at), start_bound)
        interval_end = min(as_utc(ended_at) if ended_at else end_bound, end_bound)
        if interval_end > interval_start:
            intervals.append((interval_start, interval_end))

    return merge_intervals(intervals)


def merge_intervals(
    intervals: list[tuple[datetime, datetime]],
) -> list[tuple[datetime, datetime]]:
    merged: list[tuple[datetime, datetime]] = []
    for start, end in sorted(intervals):
        if not merged or start > merged[-1][1]:
            merged.append((start, end))
        else:
            merged[-1] = (merged[-1][0], max(merged[-1][1], end))
    return merged


def interval_seconds(intervals: list[tuple[datetime, datetime]]) -> int:
    return sum(int((end - start).total_seconds()) for start, end in intervals)
