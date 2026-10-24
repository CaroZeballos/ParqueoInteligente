from typing import Annotated

from fastapi import Depends, Header, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import verify_device_key
from app.db.session import get_db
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
