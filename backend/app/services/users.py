import secrets
import uuid

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.models.auth import Administrator, Role, User
from app.models.parking_ops import SpecialAccess, Vehicle, VehicleUserType
from app.services.parking_ops import normalize_plate

SPECIAL_USER_TYPES = ("ADMINISTRADOR", "PERSONAL_AUTORIZADO")


def user_grants_special_access(user_type: str, active: bool) -> bool:
    return bool(active) and user_type in SPECIAL_USER_TYPES


def _ensure_email_available(db: Session, email: str | None, exclude_user_id: uuid.UUID | None = None) -> None:
    if not email:
        return
    normalized = email.strip().lower()
    if db.scalar(select(Administrator.id).where(Administrator.email == normalized)) is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={"code": "correo_registrado", "message": "Este correo ya está registrado"},
        )
    stmt = select(User.id).where(User.email == normalized)
    if exclude_user_id is not None:
        stmt = stmt.where(User.id != exclude_user_id)
    if db.scalar(stmt) is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={"code": "correo_registrado", "message": "Este correo ya está registrado"},
        )


def sync_user_special_access(db: Session, user: User) -> None:
    """Sincroniza el tipo de vehículo y los registros de acceso especial con el estado del usuario."""
    grants_special = user_grants_special_access(user.user_type, user.active)
    category = "administrador" if user.user_type == "ADMINISTRADOR" else "personal"

    vehicles = list(db.scalars(select(Vehicle).where(Vehicle.user_id == user.id)).all())
    active_plates = set()

    for vehicle in vehicles:
        if grants_special and vehicle.active:
            active_plates.add(vehicle.plate)
            vehicle.user_type = VehicleUserType.SPECIAL.value
            special = db.scalar(select(SpecialAccess).where(SpecialAccess.plate == vehicle.plate))
            if special is None:
                db.add(
                    SpecialAccess(
                        plate=vehicle.plate,
                        holder_name=user.name,
                        category=category,
                        active=True,
                        notes=f"Sincronizado desde usuario ({user.user_type})",
                        user_id=user.id,
                    )
                )
            else:
                special.holder_name = user.name
                special.category = category
                special.active = True
                special.user_id = user.id
                special.notes = f"Sincronizado desde usuario ({user.user_type})"
        else:
            vehicle.user_type = VehicleUserType.VISITOR.value
            special = db.scalar(select(SpecialAccess).where(SpecialAccess.plate == vehicle.plate))
            if special is not None and special.user_id == user.id:
                special.active = False

    # Desactiva cualquier acceso especial huérfano del usuario cuya placa ya no esté activa
    user_specials = list(db.scalars(select(SpecialAccess).where(SpecialAccess.user_id == user.id)).all())
    for sp in user_specials:
        if not grants_special or sp.plate not in active_plates:
            sp.active = False


def _attach_or_reactivate_plate(db: Session, user: User, raw_plate: str) -> Vehicle:
    plate = normalize_plate(raw_plate)
    vehicle = db.scalar(select(Vehicle).where(Vehicle.plate == plate))

    if vehicle is not None:
        if vehicle.active and vehicle.user_id == user.id:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={"code": "placa_duplicada", "message": f"La placa {plate} ya está asociada a este usuario"},
            )
        if vehicle.active and vehicle.user_id is not None and vehicle.user_id != user.id:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={"code": "placa_duplicada", "message": f"La placa {plate} ya pertenece a otro usuario activo"},
            )
        vehicle.user_id = user.id
        vehicle.active = True
        vehicle.user_type = (
            VehicleUserType.SPECIAL.value
            if user_grants_special_access(user.user_type, user.active)
            else VehicleUserType.VISITOR.value
        )
        return vehicle

    vehicle = Vehicle(
        plate=plate,
        user_id=user.id,
        active=True,
        user_type=(
            VehicleUserType.SPECIAL.value
            if user_grants_special_access(user.user_type, user.active)
            else VehicleUserType.VISITOR.value
        ),
    )
    db.add(vehicle)
    db.flush()
    return vehicle


def create_user_with_plates(
    db: Session,
    *,
    nombre: str,
    correo: str | None,
    telefono: str | None,
    tipo_usuario: str,
    activo: bool,
    password: str | None,
    placas: list[str],
) -> User:
    clean_name = nombre.strip()
    if len(clean_name) < 2:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail={"code": "nombre_invalido", "message": "El nombre debe tener al menos 2 caracteres"},
        )

    clean_email = correo.strip().lower() if correo else None
    _ensure_email_available(db, clean_email)

    role_name = "administrador" if tipo_usuario == "ADMINISTRADOR" else "usuario"
    role = db.scalar(select(Role).where(Role.name == role_name))
    if role is None:
        role = db.scalar(select(Role).where(Role.name == "usuario"))
    if role is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={"code": "rol_no_disponible", "message": "No hay roles configurados"},
        )

    raw_password = password if password else secrets.token_urlsafe(24)
    user = User(
        id=uuid.uuid4(),
        name=clean_name,
        email=clean_email,
        phone=telefono.strip() if telefono else None,
        user_type=tipo_usuario,
        active=activo,
        password_hash=hash_password(raw_password),
        role_id=role.id,
    )
    db.add(user)
    db.flush()

    seen_plates: set[str] = set()
    for raw_plate in placas:
        if not raw_plate or not raw_plate.strip():
            continue
        norm = normalize_plate(raw_plate)
        if norm in seen_plates:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={"code": "placa_duplicada", "message": f"La placa {norm} está repetida en el registro"},
            )
        seen_plates.add(norm)
        _attach_or_reactivate_plate(db, user, norm)

    sync_user_special_access(db, user)
    db.commit()
    db.refresh(user)
    return user


def update_user_record(
    db: Session,
    user_id: uuid.UUID,
    *,
    nombre: str | None = None,
    correo: str | None = None,
    correo_enviado: bool = False,
    telefono: str | None = None,
    telefono_enviado: bool = False,
    tipo_usuario: str | None = None,
    activo: bool | None = None,
    password: str | None = None,
) -> User:
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "usuario_no_encontrado", "message": "Usuario no encontrado"},
        )

    if nombre is not None:
        clean_name = nombre.strip()
        if len(clean_name) < 2:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail={"code": "nombre_invalido", "message": "El nombre debe tener al menos 2 caracteres"},
            )
        user.name = clean_name

    if correo_enviado:
        clean_email = correo.strip().lower() if correo else None
        _ensure_email_available(db, clean_email, exclude_user_id=user.id)
        user.email = clean_email

    if telefono_enviado:
        user.phone = telefono.strip() if telefono else None

    if tipo_usuario is not None:
        user.user_type = tipo_usuario
        role_name = "administrador" if tipo_usuario == "ADMINISTRADOR" else "usuario"
        role = db.scalar(select(Role).where(Role.name == role_name))
        if role is not None:
            user.role_id = role.id

    if activo is not None:
        user.active = activo

    if password is not None:
        user.password_hash = hash_password(password)

    sync_user_special_access(db, user)
    db.commit()
    db.refresh(user)
    return user


def add_plate_for_user(db: Session, user_id: uuid.UUID, raw_plate: str) -> Vehicle:
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "usuario_no_encontrado", "message": "Usuario no encontrado"},
        )
    vehicle = _attach_or_reactivate_plate(db, user, raw_plate)
    sync_user_special_access(db, user)
    db.commit()
    db.refresh(vehicle)
    return vehicle


def update_plate_for_user(
    db: Session,
    user_id: uuid.UUID,
    vehicle_id: int,
    *,
    raw_plate: str | None = None,
    activo: bool | None = None,
) -> Vehicle:
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "usuario_no_encontrado", "message": "Usuario no encontrado"},
        )
    vehicle = db.get(Vehicle, vehicle_id)
    if vehicle is None or vehicle.user_id != user.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "placa_no_encontrada", "message": "Placa no encontrada para este usuario"},
        )

    if raw_plate is not None:
        new_plate = normalize_plate(raw_plate)
        if new_plate != vehicle.plate:
            conflict = db.scalar(
                select(Vehicle).where(Vehicle.plate == new_plate, Vehicle.id != vehicle.id)
            )
            if conflict is not None:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail={"code": "placa_duplicada", "message": f"La placa {new_plate} ya está registrada"},
                )
            old_special = db.scalar(select(SpecialAccess).where(SpecialAccess.plate == vehicle.plate))
            if old_special is not None and old_special.user_id == user.id:
                old_special.active = False
            vehicle.plate = new_plate

    if activo is not None:
        vehicle.active = activo

    sync_user_special_access(db, user)
    db.commit()
    db.refresh(vehicle)
    return vehicle
