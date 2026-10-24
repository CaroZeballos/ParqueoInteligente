import uuid

from fastapi import APIRouter, HTTPException, status
from sqlalchemy import select

from app.api.dependencies import DatabaseSession
from app.core.security import hash_password, verify_password
from app.models.auth import Administrator, Role, User
from app.schemas.auth import LoginRequest, LoginResponse, RegisterRequest

router = APIRouter(prefix="/auth", tags=["autenticación"])


@router.post("/login", response_model=LoginResponse)
def login(payload: LoginRequest, db: DatabaseSession) -> LoginResponse:
    email = payload.correo.lower()
    administrator = db.scalar(select(Administrator).where(Administrator.email == email))
    if administrator and verify_password(payload.password, administrator.password_hash):
        return LoginResponse(email=administrator.email, nombre=administrator.name, rol="administrador")

    user = db.scalar(select(User).where(User.email == email))
    if user and user.active and verify_password(payload.password, user.password_hash):
        return LoginResponse(email=user.email, nombre=user.name, rol="usuario")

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
