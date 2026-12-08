import uuid
from typing import Annotated

from fastapi import Depends, Header, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.security import verify_access_token, verify_device_key
from app.db.session import get_db
from app.models.auth import Administrator, User
from app.models.device import Device

DatabaseSession = Annotated[Session, Depends(get_db)]


def authenticate_device(
    db: DatabaseSession,
    device_identifier: Annotated[str | None, Header(alias="X-Device-ID")] = None,
    device_key: Annotated[str | None, Header(alias="X-Device-Key")] = None,
) -> Device:
    unauthorized = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail={"code": "dispositivo_no_autorizado", "message": "Credenciales de dispositivo inválidas"},
        headers={"WWW-Authenticate": "DeviceKey"},
    )
    if not device_identifier or not device_key:
        raise unauthorized

    device = db.scalar(select(Device).where(Device.identifier == device_identifier))
    if device is None or not device.active or not verify_device_key(device_key, device.key_hash):
        raise unauthorized
    return device


AuthenticatedDevice = Annotated[Device, Depends(authenticate_device)]


def require_authenticated_actor(
    db: DatabaseSession,
    settings: Annotated[Settings, Depends(get_settings)],
    authorization: Annotated[str | None, Header(alias="Authorization")] = None,
) -> dict:
    unauthorized = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail={"code": "no_autenticado", "message": "Debes iniciar sesión para realizar esta operación"},
        headers={"WWW-Authenticate": "Bearer"},
    )
    if not authorization or not authorization.lower().startswith("bearer "):
        raise unauthorized

    token = authorization.split(" ", 1)[1].strip()
    payload = verify_access_token(token, settings.auth_secret_key)
    if not payload:
        raise unauthorized

    kind = payload.get("kind")
    sub = payload.get("sub")
    if kind == "admin":
        try:
            admin_id = int(sub)
        except (TypeError, ValueError):
            raise unauthorized
        admin = db.get(Administrator, admin_id)
        if admin is None:
            raise unauthorized
        return {
            "id": str(admin.id),
            "email": admin.email,
            "nombre": admin.name,
            "rol": "administrador",
            "kind": "admin",
            "user_type": "ADMINISTRADOR",
        }

    if kind == "user":
        try:
            user_uuid = uuid.UUID(str(sub))
        except (TypeError, ValueError):
            raise unauthorized
        user = db.get(User, user_uuid)
        if user is None or not user.active:
            raise unauthorized
        effective_rol = "administrador" if user.user_type == "ADMINISTRADOR" else "usuario"
        return {
            "id": str(user.id),
            "email": user.email,
            "nombre": user.name,
            "rol": effective_rol,
            "kind": "user",
            "user_type": user.user_type,
        }

    raise unauthorized


AuthenticatedActor = Annotated[dict, Depends(require_authenticated_actor)]


def require_admin(
    actor: Annotated[dict, Depends(require_authenticated_actor)],
) -> dict:
    if actor.get("rol") != "administrador":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={
                "code": "solo_administradores",
                "message": "Solo los administradores autenticados pueden gestionar usuarios y placas",
            },
        )
    return actor


AdminActor = Annotated[dict, Depends(require_admin)]
