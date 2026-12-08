from fastapi import APIRouter

from app.api import auth, entry_events, health, my_account, parking_ops, readings, spaces, users

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(spaces.router)
api_router.include_router(readings.router)
api_router.include_router(entry_events.router)
api_router.include_router(parking_ops.router)
api_router.include_router(auth.router)
api_router.include_router(users.router)
api_router.include_router(my_account.router)
