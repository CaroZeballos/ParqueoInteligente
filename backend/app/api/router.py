from fastapi import APIRouter

from app.api import auth, entry_events, health, readings, spaces, users

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(spaces.router)
api_router.include_router(readings.router)
api_router.include_router(entry_events.router)
api_router.include_router(auth.router)
api_router.include_router(users.router)
