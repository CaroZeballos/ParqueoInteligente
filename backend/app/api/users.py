import uuid

from fastapi import APIRouter, HTTPException, Query, status
from sqlalchemy import select

from app.api.dependencies import AdminActor, DatabaseSession
from app.models.auth import Administrator, User
from app.models.parking_ops import SpecialAccess, Vehicle
from app.schemas.user import (
    PlateCreateRequest,
    PlateUpdateRequest,
    UserCreateRequest,
    UserListItem,
    UserResponse,
    UserUpdateRequest,
    VehiclePlateItem,
)
from app.services.users import (
    add_plate_for_user,
    create_user_with_plates,
    update_plate_for_user,
    update_user_record,
    user_grants_special_access,
)

router = APIRouter(prefix="/usuarios", tags=["usuarios"])


def _to_plate_item(vehicle: Vehicle, has_special: bool) -> VehiclePlateItem:
    return VehiclePlateItem(
        id=vehicle.id,
        placa=vehicle.plate,
        tipo_usuario=vehicle.user_type,
        activo=vehicle.active,
        acceso_especial=has_special and vehicle.active,
    )


def _to_user_item(user: User, db: DatabaseSession) -> UserResponse:
    vehicles = list(
        db.scalars(
            select(Vehicle)
            .where(Vehicle.user_id == user.id)
            .order_by(Vehicle.active.desc(), Vehicle.plate.asc())
        ).all()
    )
    grants_special = user_grants_special_access(user.user_type, user.active)
    rol_label = "Administrador" if user.user_type == "ADMINISTRADOR" else "Usuario"
    return UserResponse(
        id=str(user.id),
        nombre=user.name,
        correo=user.email,
        telefono=user.phone,
        rol=rol_label,
        tipo_usuario=user.user_type,
        activo=user.active,
        acceso_especial=grants_special,
        puede_editar=True,
        placas=[_to_plate_item(v, grants_special) for v in vehicles],
        created_at=user.created_at,
    )


@router.get("", response_model=list[UserListItem])
def list_users(
    db: DatabaseSession,
    q: str | None = Query(default=None, max_length=100),
) -> list[UserListItem]:
    administrators = db.scalars(select(Administrator).order_by(Administrator.name)).all()
    users = db.scalars(select(User).order_by(User.created_at.desc())).all()

    items: list[UserListItem] = [
        UserListItem(
            id=f"admin-{administrator.id}",
            nombre=administrator.name,
            correo=administrator.email,
            telefono=None,
            rol="Administrador",
            tipo_usuario="ADMINISTRADOR",
            activo=True,
            acceso_especial=True,
            puede_editar=False,
            placas=[],
        )
        for administrator in administrators
    ] + [_to_user_item(user, db) for user in users]

    if q and q.strip():
        needle = q.strip().lower()
        needle_plate = needle.replace(" ", "").replace("-", "")
        items = [
            item
            for item in items
            if needle in item.nombre.lower()
            or (item.correo and needle in item.correo.lower())
            or any(needle_plate in p.placa.lower() for p in item.placas)
        ]

    return items


@router.post("", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def create_user(
    payload: UserCreateRequest,
    db: DatabaseSession,
    _admin: AdminActor,
) -> UserResponse:
    user = create_user_with_plates(
        db,
        nombre=payload.nombre,
        correo=str(payload.correo) if payload.correo else None,
        telefono=payload.telefono,
        tipo_usuario=payload.tipo_usuario,
        activo=payload.activo,
        password=payload.password,
        placas=payload.placas,
    )
    return _to_user_item(user, db)


@router.patch("/{user_id}", response_model=UserResponse)
def edit_user(
    user_id: uuid.UUID,
    payload: UserUpdateRequest,
    db: DatabaseSession,
    _admin: AdminActor,
) -> UserResponse:
    fields = payload.model_fields_set
    user = update_user_record(
        db,
        user_id,
        nombre=payload.nombre,
        correo=str(payload.correo) if payload.correo else None,
        correo_enviado="correo" in fields,
        telefono=payload.telefono,
        telefono_enviado="telefono" in fields,
        tipo_usuario=payload.tipo_usuario,
        activo=payload.activo,
        password=payload.password,
    )
    return _to_user_item(user, db)


@router.post("/{user_id}/desactivar", response_model=UserResponse)
def deactivate_user(
    user_id: uuid.UUID,
    db: DatabaseSession,
    _admin: AdminActor,
) -> UserResponse:
    user = update_user_record(db, user_id, activo=False)
    return _to_user_item(user, db)


@router.post("/{user_id}/placas", response_model=VehiclePlateItem, status_code=status.HTTP_201_CREATED)
def add_user_plate(
    user_id: uuid.UUID,
    payload: PlateCreateRequest,
    db: DatabaseSession,
    _admin: AdminActor,
) -> VehiclePlateItem:
    vehicle = add_plate_for_user(db, user_id, payload.placa)
    user = db.get(User, user_id)
    has_special = user_grants_special_access(user.user_type, user.active)
    return _to_plate_item(vehicle, has_special)


@router.patch("/{user_id}/placas/{vehicle_id}", response_model=VehiclePlateItem)
def edit_user_plate(
    user_id: uuid.UUID,
    vehicle_id: int,
    payload: PlateUpdateRequest,
    db: DatabaseSession,
    _admin: AdminActor,
) -> VehiclePlateItem:
    vehicle = update_plate_for_user(
        db,
        user_id,
        vehicle_id,
        raw_plate=payload.placa,
        activo=payload.activo,
    )
    user = db.get(User, user_id)
    has_special = user_grants_special_access(user.user_type, user.active)
    return _to_plate_item(vehicle, has_special)


@router.delete("/{user_id}/placas/{vehicle_id}", response_model=VehiclePlateItem)
def deactivate_user_plate(
    user_id: uuid.UUID,
    vehicle_id: int,
    db: DatabaseSession,
    _admin: AdminActor,
) -> VehiclePlateItem:
    vehicle = update_plate_for_user(db, user_id, vehicle_id, activo=False)
    user = db.get(User, user_id)
    has_special = user_grants_special_access(user.user_type, user.active)
    return _to_plate_item(vehicle, has_special)
