import uuid

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select

from app.api.dependencies import DatabaseSession
from app.core.config import Settings, get_settings
from app.core.security import create_access_token, hash_password, verify_password
from app.models.auth import Administrator, Role, User
from app.schemas.auth import LoginRequest, LoginResponse, LoginWithTokenResponse, RegisterRequest

router = APIRouter(prefix="/auth", tags=["autenticación"])


@router.post("/login", response_model=LoginWithTokenResponse)
def login(
    payload: LoginRequest,
    db: DatabaseSession,
    settings: Annotated[Settings, Depends(get_settings)],
) -> LoginWithTokenResponse:
    email = payload.correo.lower()
    administrator = db.scalar(select(Administrator).where(Administrator.email == email))
    if administrator and verify_password(payload.password, administrator.password_hash):
        token = create_access_token(
            {"sub": str(administrator.id), "email": administrator.email, "kind": "admin", "rol": "administrador"},
            settings.auth_secret_key,
            settings.auth_token_ttl_seconds,
        )
        return LoginWithTokenResponse(
            email=administrator.email,
            nombre=administrator.name,
            rol="administrador",
            token=token,
        )

    user = db.scalar(select(User).where(User.email == email))
    if user and user.active and verify_password(payload.password, user.password_hash):
        effective_rol = "administrador" if user.user_type == "ADMINISTRADOR" else "usuario"
        token = create_access_token(
            {"sub": str(user.id), "email": user.email or "", "kind": "user", "rol": effective_rol},
            settings.auth_secret_key,
            settings.auth_token_ttl_seconds,
        )
        return LoginWithTokenResponse(
            email=user.email or "",
            nombre=user.name,
            rol=effective_rol,
            token=token,
        )

    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail={"code": "credenciales_invalidas", "message": "Correo o contraseña incorrectos"},
    )


@router.post("/registro", response_model=LoginResponse, status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, db: DatabaseSession) -> LoginResponse:
    email = str(payload.correo).strip().lower()
    name = payload.nombre.strip()
    if len(name) < 2:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={"code": "nombre_invalido", "message": "El nombre debe tener al menos 2 caracteres"},
        )

    email_in_use = db.scalar(select(Administrator.id).where(Administrator.email == email))
    if email_in_use is None:
        email_in_use = db.scalar(select(User.id).where(User.email == email))
    if email_in_use is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={"code": "correo_registrado", "message": "Este correo ya está registrado"},
        )

    user_role = db.scalar(select(Role).where(Role.name == "usuario"))
    if user_role is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={"code": "rol_no_disponible", "message": "No se pudo asignar el rol de usuario"},
        )

    user = User(
        id=uuid.uuid4(),
        name=name,
        email=email,
        password_hash=hash_password(payload.password),
        role_id=user_role.id,
        active=True,
    )
    db.add(user)
    db.commit()

    return LoginResponse(email=user.email, nombre=user.name, rol="usuario")
