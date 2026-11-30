from fastapi import APIRouter

from app.api.v1 import agents, alerts, analytics, dashboard, demo_agent, sessions

router = APIRouter(prefix="/api")
router.include_router(dashboard.router, tags=["dashboard"])
router.include_router(agents.router, tags=["agents"])
router.include_router(analytics.router, tags=["analytics"])
router.include_router(alerts.router, tags=["alerts"])
router.include_router(sessions.router, tags=["sessions"])
router.include_router(demo_agent.router, tags=["demo agent"])
