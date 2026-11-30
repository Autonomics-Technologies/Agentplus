from datetime import timedelta
from typing import Any

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.activity import as_utc
from app.core.database import get_db
from app.models import Alert, User
from app.services.monitoring import (
    get_primary_organization,
    get_status_thresholds,
    get_user_status,
    utc_now,
)

router = APIRouter()


@router.get("/alerts")
def list_alerts(session: Session = Depends(get_db)) -> list[dict[str, Any]]:
    organization = get_primary_organization(session)
    if organization is None:
        return []

    now = utc_now()
    persisted_alerts = list(
        session.scalars(
            select(Alert)
            .where(Alert.organization_id == organization.id)
            .order_by(Alert.triggered_at.desc())
            .limit(50)
        )
    )
    alerts = [
        {
            "id": str(alert.id),
            "user_id": str(alert.user_id),
            "employee": alert.user.name,
            "agent": alert.agent.name if alert.agent else None,
            "alert_type": alert.alert_type,
            "message": alert.message,
            "triggered_at": alert.triggered_at,
            "is_resolved": alert.is_resolved,
        }
        for alert in persisted_alerts
    ]
    active_user_ids = {
        alert["user_id"] for alert in alerts if not alert["is_resolved"]
    }

    users = session.scalars(
        select(User).where(User.organization_id == organization.id, User.is_active.is_(True))
    )
    for user in users:
        status, last_activity_at = get_user_status(session, user, now)
        thresholds = get_status_thresholds(session, user.organization_id)
        if (
            last_activity_at is None
            or status.value != "red"
            or str(user.id) in active_user_ids
        ):
            continue
        idle_seconds = max(0, int((now - as_utc(last_activity_at)).total_seconds()))
        if idle_seconds < thresholds.long_idle_alert_minutes * 60:
            continue
        alerts.append(
            {
                "id": f"current-{user.id}",
                "user_id": str(user.id),
                "employee": user.name,
                "agent": None,
                "alert_type": "LONG_IDLE",
                "message": f"No agent activity for {idle_seconds // 60} minutes",
                "triggered_at": as_utc(last_activity_at)
                + timedelta(minutes=thresholds.long_idle_alert_minutes),
                "is_resolved": False,
            }
        )
    return alerts
