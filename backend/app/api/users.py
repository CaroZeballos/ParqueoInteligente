from fastapi import APIRouter
from sqlalchemy import select

from app.api.dependencies import DatabaseSession
from app.models.auth import Administrator, User
from app.schemas.user import UserListItem

router = APIRouter(prefix="/usuarios", tags=["usuarios"])


@router.get("", response_model=list[UserListItem])
def list_users(db: DatabaseSession) -> list[UserListItem]:
    administrators = db.scalars(select(Administrator).order_by(Administrator.name)).all()
    users = db.scalars(select(User).order_by(User.created_at.desc())).all()

    return [
        UserListItem(
            id=str(administrator.id),
            nombre=administrator.name,
            correo=administrator.email,
            rol="Administrador",
            activo=True,
        )
        for administrator in administrators
    ] + [
        UserListItem(
            id=str(user.id),
            nombre=user.name,
            correo=user.email,
            rol="Usuario",
            activo=user.active,
        )
        for user in users
    ]
