from fastapi import APIRouter

from app.api.routes import aircraft, alerts, auth, dashboard, health, rules

api_router = APIRouter(prefix="/api")
api_router.include_router(health.router)
api_router.include_router(auth.router)
api_router.include_router(aircraft.router)
api_router.include_router(alerts.router)
api_router.include_router(rules.router)
api_router.include_router(dashboard.router)

__all__ = ["api_router"]
