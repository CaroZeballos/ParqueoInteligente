from fastapi import APIRouter
from sqlalchemy import text

from app.api.dependencies import DatabaseSession

router = APIRouter(tags=["salud"])


@router.get("/health")
def health(db: DatabaseSession) -> dict[str, str]:
    db.execute(text("SELECT 1"))
    return {"status": "ok", "database": "ok"}
