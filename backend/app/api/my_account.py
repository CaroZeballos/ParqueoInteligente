import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException, status
from sqlalchemy import select

from app.api.dependencies import AuthenticatedActor, DatabaseSession
from app.api.parking_ops import to_session_response
from app.api.users import _to_plate_item
from app.models.auth import Administrator, User
from app.models.parking_ops import ParkingSession, Vehicle, VehicleUserType
from app.schemas.user import (
    MyAccountSummaryResponse,
    MyActiveSessionItem,
    MyProfileUpdateRequest,
    PlateCreateRequest,
    PlateUpdateRequest,
    VehiclePlateItem,
)
from app.services.parking_ops import (
    ACTIVE_SESSION_STATUSES,
    calculate_duration_minutes,
    calculate_visitor_amount_bs,
    get_or_create_system_config,
)
from app.services.users import (
    add_plate_for_user,
    update_plate_for_user,
    update_user_record,
    user_grants_special_access,
)

router = APIRouter(prefix="/mi-cuenta", tags=["mi-cuenta"])


def _require_user_row(db: DatabaseSession, actor: dict) -> User:
    if actor.get("kind") != "user":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={
                "code": "perfil_administrador_sistema",
                "message": "La cuenta administrativa base se gestiona desde el panel de usuarios",
            },
        )
    user = db.get(User, uuid.UUID(str(actor["id"])))
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "usuario_no_encontrado", "message": "Usuario no encontrado"},
        )
    return user


@router.get("/resumen", response_model=MyAccountSummaryResponse)
def get_my_account_summary(
    db: DatabaseSession,
    actor: AuthenticatedActor,
) -> MyAccountSummaryResponse:
    cfg = get_or_create_system_config(db)
    now = datetime.now(timezone.utc)

    if actor.get("kind") == "admin":
        admin = db.get(Administrator, int(actor["id"]))
        if admin is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail={"code": "usuario_no_encontrado", "message": "Administrador no encontrado"})
        return MyAccountSummaryResponse(
            id=f"admin-{admin.id}",
            nombre=admin.name,
            correo=admin.email,
            telefono=None,
            rol="administrador",
            tipo_usuario="ADMINISTRADOR",
            acceso_especial=True,
            puede_editar=False,
            tarifa_por_hora_bs=cfg.hourly_rate_bs,
            moneda=cfg.currency,
            placas=[],
            sesiones_activas=[],
            sesiones_recientes=[],
        )

    user = _require_user_row(db, actor)
    grants_special = user_grants_special_access(user.user_type, user.active)
    vehicles = list(
        db.scalars(
            select(Vehicle)
            .where(Vehicle.user_id == user.id)
            .order_by(Vehicle.active.desc(), Vehicle.plate.asc())
        ).all()
    )
    plates = [v.plate for v in vehicles]

    active_items: list[MyActiveSessionItem] = []
    recent_items = []
    if plates:
        active_rows = list(
            db.scalars(
                select(ParkingSession)
                .where(
                    ParkingSession.plate.in_(plates),
                    ParkingSession.status.in_(ACTIVE_SESSION_STATUSES),
                )
                .order_by(ParkingSession.entry_at.desc())
            ).all()
        )
        for sess in active_rows:
            base = to_session_response(sess)
            elapsed = calculate_duration_minutes(sess.entry_at, now)
            is_exempt = sess.user_type == VehicleUserType.SPECIAL.value or grants_special
            estimated = 0.0 if is_exempt else calculate_visitor_amount_bs(elapsed, cfg)
            active_items.append(
                MyActiveSessionItem(
                    **base.model_dump(),
                    tiempo_transcurrido_minutos=elapsed,
                    monto_estimado_bs=estimated,
                    moneda=cfg.currency,
                )
            )

        recent_rows = list(
            db.scalars(
                select(ParkingSession)
                .where(ParkingSession.plate.in_(plates))
                .order_by(ParkingSession.entry_at.desc())
                .limit(30)
            ).all()
        )
        recent_items = [to_session_response(sess) for sess in recent_rows]

    effective_rol = "administrador" if user.user_type == "ADMINISTRADOR" else "usuario"
    return MyAccountSummaryResponse(
        id=str(user.id),
        nombre=user.name,
        correo=user.email,
        telefono=user.phone,
        rol=effective_rol,
        tipo_usuario=user.user_type,
        acceso_especial=grants_special,
        puede_editar=True,
        tarifa_por_hora_bs=cfg.hourly_rate_bs,
        moneda=cfg.currency,
        placas=[_to_plate_item(v, grants_special) for v in vehicles],
        sesiones_activas=active_items,
        sesiones_recientes=recent_items,
    )


@router.patch("/perfil", response_model=MyAccountSummaryResponse)
def update_my_profile(
    payload: MyProfileUpdateRequest,
    db: DatabaseSession,
    actor: AuthenticatedActor,
) -> MyAccountSummaryResponse:
    user = _require_user_row(db, actor)
    fields = payload.model_fields_set
    update_user_record(
        db,
        user.id,
        nombre=payload.nombre,
        telefono=payload.telefono,
        password=payload.password,
        telefono_enviado="telefono" in fields,
    )
    return get_my_account_summary(db=db, actor=actor)


@router.post("/placas", response_model=VehiclePlateItem, status_code=status.HTTP_201_CREATED)
def add_my_plate(
    payload: PlateCreateRequest,
    db: DatabaseSession,
    actor: AuthenticatedActor,
) -> VehiclePlateItem:
    user = _require_user_row(db, actor)
    vehicle = add_plate_for_user(db, user.id, payload.placa)
    db.refresh(user)
    return _to_plate_item(vehicle, user_grants_special_access(user.user_type, user.active))


@router.patch("/placas/{vehicle_id}", response_model=VehiclePlateItem)
def edit_my_plate(
    vehicle_id: int,
    payload: PlateUpdateRequest,
    db: DatabaseSession,
    actor: AuthenticatedActor,
) -> VehiclePlateItem:
    user = _require_user_row(db, actor)
    vehicle = update_plate_for_user(
        db,
        user.id,
        vehicle_id,
        placa=payload.placa,
        activo=payload.activo,
    )
    db.refresh(user)
    return _to_plate_item(vehicle, user_grants_special_access(user.user_type, user.active))


@router.delete("/placas/{vehicle_id}", response_model=VehiclePlateItem)
def deactivate_my_plate(
    vehicle_id: int,
    db: DatabaseSession,
    actor: AuthenticatedActor,
) -> VehiclePlateItem:
    user = _require_user_row(db, actor)
    vehicle = update_plate_for_user(db, user.id, vehicle_id, activo=False)
    db.refresh(user)
    return _to_plate_item(vehicle, user_grants_special_access(user.user_type, user.active))
