import json
import math
import re
from datetime import datetime, time as dt_time, timedelta, timezone
from zoneinfo import ZoneInfo

from fastapi import HTTPException, status
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.security import hash_device_key
from app.models.device import Device
from app.models.entry_event import EntryEvent
from app.models.parking_ops import (
    BarrierCommand,
    BarrierCommandName,
    BarrierCommandStatus,
    BarrierGate,
    CameraState,
    ExitEvent,
    OperationMode,
    ParkingSession,
    Payment,
    PaymentStatus,
    SessionStatus,
    SpecialAccess,
    SystemConfig,
    Vehicle,
    VehicleUserType,
)
from app.models.sensor_reading import SensorReading
from app.models.space import LogicalState, PhysicalState, Space
from app.services.spaces import ensure_aware, is_reading_fresh
from app.services.statistics import current_day_utc_bounds

PLATE_PATTERN = re.compile(r"^[A-Z0-9]{4,12}$")
ACTIVE_SESSION_STATUSES = (
    SessionStatus.SEARCHING.value,
    SessionStatus.PARKED.value,
    SessionStatus.WAITING_SPACE_CONFIRMATION.value,
    SessionStatus.WAITING_PAYMENT.value,
    SessionStatus.EXIT_AUTHORIZED.value,
)
WAITING_PARKING_STATUSES = (
    SessionStatus.SEARCHING.value,
    SessionStatus.WAITING_SPACE_CONFIRMATION.value,
)


def normalize_plate(raw_text: str) -> str:
    candidate = raw_text.strip()
    if candidate.startswith("{"):
        try:
            parsed = json.loads(candidate)
            if isinstance(parsed, dict):
                candidate = str(parsed.get("placa") or parsed.get("plate") or parsed.get("codigo") or "")
        except json.JSONDecodeError:
            pass

    for prefix in ("PARKEOOO:", "PARKIOT:", "PLACA:", "PLATE:"):
        if candidate.upper().startswith(prefix):
            candidate = candidate[len(prefix):]
            break

    normalized = re.sub(r"[\s\-_]+", "", candidate.upper())
    if not PLATE_PATTERN.fullmatch(normalized):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail={
                "code": "qr_invalido",
                "message": "El contenido del QR no corresponde a una placa válida (4-12 caracteres alfanuméricos)",
            },
        )
    return normalized


def get_or_create_system_config(db: Session) -> SystemConfig:
    cfg = db.get(SystemConfig, 1)
    if cfg is None:
        cfg = SystemConfig(
            id=1,
            operation_mode=OperationMode.REAL.value,
            hourly_rate_bs=5.0,
            billing_fraction_minutes=30,
            grace_minutes=0,
            currency="Bs",
        )
        db.add(cfg)
        db.flush()
    return cfg


def ensure_camera_rows(db: Session) -> list[CameraState]:
    rows = []
    for code in (BarrierGate.ENTRY.value, BarrierGate.EXIT.value):
        cam = db.get(CameraState, code)
        if cam is None:
            cam = CameraState(code=code, connected=False, source="DESCONECTADA")
            db.add(cam)
            db.flush()
        rows.append(cam)
    return rows


def record_camera_activity(
    db: Session,
    gate_code: str,
    origin: str,
    plate: str | None = None,
    error_message: str | None = None,
    now: datetime | None = None,
) -> CameraState:
    ensure_camera_rows(db)
    cam = db.get(CameraState, gate_code)
    ref_now = now or datetime.now(timezone.utc)
    cam.connected = origin != "DESCONECTADA"
    cam.source = origin
    cam.last_heartbeat_at = ref_now
    if plate is not None:
        cam.last_plate = plate
        cam.last_read_at = ref_now
        cam.last_error = None
    if error_message is not None:
        cam.last_error = error_message
    return cam


def calculate_duration_minutes(entry_at: datetime, reference_at: datetime) -> int:
    start = ensure_aware(entry_at)
    end = ensure_aware(reference_at)
    seconds = max(0, int((end - start).total_seconds()))
    return max(1, math.ceil(seconds / 60))


def calculate_visitor_amount_bs(duration_minutes: int, cfg: SystemConfig) -> float:
    if duration_minutes <= cfg.grace_minutes:
        return 0.0
    fraction = max(1, cfg.billing_fraction_minutes)
    billable_minutes = duration_minutes - cfg.grace_minutes
    fractions = math.ceil(billable_minutes / fraction)
    rate_per_fraction = cfg.hourly_rate_bs * (fraction / 60.0)
    return round(fractions * rate_per_fraction, 2)


def get_enabled_spaces(db: Session) -> list[Space]:
    return list(
        db.scalars(
            select(Space)
            .where(Space.sensor_installed.is_(True))
            .order_by(Space.proximity_order)
        ).all()
    )


def get_available_capacity(db: Session, settings: Settings, now: datetime | None = None) -> int:
    ref_now = now or datetime.now(timezone.utc)
    enabled = get_enabled_spaces(db)
    free_physical = sum(
        1
        for space in enabled
        if is_reading_fresh(space, settings, ref_now)
        and space.physical_state == PhysicalState.FREE
    )
    waiting_sessions = db.scalar(
        select(func.count(ParkingSession.id)).where(
            ParkingSession.status.in_(WAITING_PARKING_STATUSES)
        )
    ) or 0
    return max(0, free_physical - waiting_sessions)


def sync_space_transition(
    db: Session,
    space: Space,
    previous_state: PhysicalState,
    new_state: PhysicalState,
) -> None:
    """Actualiza la asociación vehículo-espacio cuando cambia la ocupación física."""
    if not space.sensor_installed:
        return

    if new_state == PhysicalState.OCCUPIED:
        existing_assigned = db.scalar(
            select(ParkingSession).where(
                ParkingSession.space_id == space.id,
                ParkingSession.status.in_(ACTIVE_SESSION_STATUSES),
            )
        )
        if existing_assigned is not None:
            space.logical_state = LogicalState.ASSIGNED
            return

        if previous_state == PhysicalState.OCCUPIED and space.logical_state == LogicalState.RESERVED:
            return

        searching = list(
            db.scalars(
                select(ParkingSession)
                .where(
                    ParkingSession.status.in_(WAITING_PARKING_STATUSES),
                    ParkingSession.space_id.is_(None),
                )
                .order_by(ParkingSession.entry_at.asc())
            ).all()
        )
        if len(searching) == 1 and searching[0].status == SessionStatus.SEARCHING.value:
            session = searching[0]
            session.space_id = space.id
            session.status = SessionStatus.PARKED.value
            session.requires_space_confirmation = False
            session.manual_assignment = False
            space.logical_state = LogicalState.ASSIGNED
        elif len(searching) > 1 and previous_state != PhysicalState.OCCUPIED:
            for session in searching:
                session.status = SessionStatus.WAITING_SPACE_CONFIRMATION.value
                session.requires_space_confirmation = True
            space.logical_state = LogicalState.RESERVED
        elif len(searching) == 0:
            homeless_parked = list(
                db.scalars(
                    select(ParkingSession)
                    .where(
                        ParkingSession.status == SessionStatus.PARKED.value,
                        ParkingSession.space_id.is_(None),
                        ParkingSession.exit_requested_at.is_(None),
                    )
                    .order_by(ParkingSession.entry_at.asc())
                ).all()
            )
            if len(homeless_parked) == 1:
                session = homeless_parked[0]
                session.space_id = space.id
                session.requires_space_confirmation = False
                space.logical_state = LogicalState.ASSIGNED

    elif new_state == PhysicalState.FREE:
        space.logical_state = LogicalState.AVAILABLE
        departed_sessions = list(
            db.scalars(
                select(ParkingSession).where(
                    ParkingSession.space_id == space.id,
                    ParkingSession.status.in_(ACTIVE_SESSION_STATUSES),
                )
            ).all()
        )
        for session in departed_sessions:
            session.space_id = None
            if session.status == SessionStatus.WAITING_SPACE_CONFIRMATION.value:
                session.status = SessionStatus.SEARCHING.value
                session.requires_space_confirmation = False


def queue_barrier_command(
    db: Session,
    command_name: str,
    mode: str,
    session_id: int | None = None,
    detail: str | None = None,
) -> BarrierCommand:
    gate = (
        BarrierGate.ENTRY.value
        if command_name in (BarrierCommandName.OPEN_ENTRY.value, BarrierCommandName.CLOSE_ENTRY.value)
        else BarrierGate.EXIT.value
    )
    order = BarrierCommand(
        gate=gate,
        command=command_name,
        session_id=session_id,
        status=BarrierCommandStatus.PENDING.value,
        operation_mode=mode,
        detail=detail,
    )
    db.add(order)
    db.flush()
    return order


def resolve_plate_authorization(db: Session, plate: str) -> tuple[str, str | None]:
    """Consulta la placa en PostgreSQL y determina tipo_usuario y propietario real."""
    vehicle = db.scalar(select(Vehicle).where(Vehicle.plate == plate))
    if vehicle is not None and vehicle.user is not None:
        user = vehicle.user
        grants_special = (
            bool(vehicle.active)
            and bool(user.active)
            and user.user_type in ("ADMINISTRADOR", "PERSONAL_AUTORIZADO")
        )
        return (
            VehicleUserType.SPECIAL.value if grants_special else VehicleUserType.VISITOR.value,
            user.name,
        )

    special = db.scalar(
        select(SpecialAccess).where(
            SpecialAccess.plate == plate,
            SpecialAccess.active.is_(True),
        )
    )
    if special is not None:
        if special.user is not None:
            grants_special = (
                bool(special.user.active)
                and special.user.user_type in ("ADMINISTRADOR", "PERSONAL_AUTORIZADO")
            )
            return (
                VehicleUserType.SPECIAL.value if grants_special else VehicleUserType.VISITOR.value,
                special.user.name,
            )
        return VehicleUserType.SPECIAL.value, special.holder_name

    return VehicleUserType.VISITOR.value, None


def process_entry_qr(
    db: Session,
    settings: Settings,
    qr_text: str,
    origin: str,
    is_simulation: bool,
) -> tuple[ParkingSession, BarrierCommand]:
    now = datetime.now(timezone.utc)
    cfg = get_or_create_system_config(db)
    if is_simulation and cfg.operation_mode != OperationMode.DEMO.value:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                "code": "solo_modo_demo",
                "message": "Las lecturas simuladas solo están permitidas en MODO DEMOSTRACIÓN",
            },
        )

    try:
        plate = normalize_plate(qr_text)
    except HTTPException as exc:
        record_camera_activity(
            db,
            BarrierGate.ENTRY.value,
            origin,
            plate=None,
            error_message=exc.detail["message"],
            now=now,
        )
        db.commit()
        raise

    record_camera_activity(db, BarrierGate.ENTRY.value, origin, plate=plate, now=now)

    active = db.scalar(
        select(ParkingSession).where(
            ParkingSession.plate == plate,
            ParkingSession.status.in_(ACTIVE_SESSION_STATUSES),
        )
    )
    if active is not None:
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                "code": "sesion_duplicada",
                "message": f"El vehículo {plate} ya tiene una sesión activa ({active.status})",
            },
        )

    available = get_available_capacity(db, settings, now)
    if available <= 0:
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                "code": "sin_espacios_disponibles",
                "message": "No existen estacionamientos disponibles en este momento",
            },
        )

    user_type, owner_name = resolve_plate_authorization(db, plate)

    vehicle = db.scalar(select(Vehicle).where(Vehicle.plate == plate))
    if vehicle is None:
        vehicle = Vehicle(plate=plate, user_type=user_type)
        db.add(vehicle)
        db.flush()
    else:
        vehicle.user_type = user_type

    mode = OperationMode.DEMO.value if (is_simulation or cfg.operation_mode == OperationMode.DEMO.value) else OperationMode.REAL.value
    session = ParkingSession(
        vehicle_id=vehicle.id,
        plate=plate,
        space_id=None,
        user_type=user_type,
        status=SessionStatus.SEARCHING.value,
        operation_mode=mode,
        entry_at=now,
        entry_qr_raw=qr_text[:255],
    )
    db.add(session)
    db.flush()

    owner_tag = f" · {owner_name}" if owner_name else ""
    order = queue_barrier_command(
        db,
        BarrierCommandName.OPEN_ENTRY.value,
        mode=mode,
        session_id=session.id,
        detail=f"Ingreso autorizado para {plate} ({user_type}{owner_tag})",
    )
    db.commit()
    db.refresh(session)
    db.refresh(order)
    return session, order


def assign_session_to_space(db: Session, session_id: int, space_id: int) -> ParkingSession:
    session = db.get(ParkingSession, session_id)
    if session is None or session.status not in ACTIVE_SESSION_STATUSES:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "sesion_no_encontrada", "message": "Sesión activa no encontrada"},
        )
    space = db.get(Space, space_id)
    if space is None or not space.sensor_installed:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "espacio_no_habilitado", "message": "El espacio no existe o no está habilitado"},
        )
    other = db.scalar(
        select(ParkingSession).where(
            ParkingSession.space_id == space.id,
            ParkingSession.id != session.id,
            ParkingSession.status.in_((SessionStatus.PARKED.value, SessionStatus.WAITING_PAYMENT.value, SessionStatus.EXIT_AUTHORIZED.value)),
        )
    )
    if other is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                "code": "espacio_ya_asociado",
                "message": f"El espacio {space.code} ya está asociado a la placa {other.plate}",
            },
        )

    session.space_id = space.id
    session.status = SessionStatus.PARKED.value
    session.requires_space_confirmation = False
    session.manual_assignment = True
    space.logical_state = LogicalState.ASSIGNED

    # Si ya quedó una única sesión esperando espacio, limpia la marca de confirmación múltiple
    remaining = list(
        db.scalars(
            select(ParkingSession).where(
                ParkingSession.status == SessionStatus.WAITING_SPACE_CONFIRMATION.value,
                ParkingSession.id != session.id,
            )
        ).all()
    )
    if len(remaining) <= 1:
        for rem in remaining:
            rem.status = SessionStatus.SEARCHING.value
            rem.requires_space_confirmation = False

    db.commit()
    db.refresh(session)
    return session


def process_exit_qr(
    db: Session,
    qr_text: str,
    origin: str,
    is_simulation: bool,
) -> tuple[ParkingSession, BarrierCommand | None, str]:
    now = datetime.now(timezone.utc)
    cfg = get_or_create_system_config(db)
    if is_simulation and cfg.operation_mode != OperationMode.DEMO.value:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                "code": "solo_modo_demo",
                "message": "Las lecturas simuladas solo están permitidas en MODO DEMOSTRACIÓN",
            },
        )

    try:
        plate = normalize_plate(qr_text)
    except HTTPException as exc:
        record_camera_activity(
            db,
            BarrierGate.EXIT.value,
            origin,
            plate=None,
            error_message=exc.detail["message"],
            now=now,
        )
        db.commit()
        raise

    record_camera_activity(db, BarrierGate.EXIT.value, origin, plate=plate, now=now)

    session = db.scalar(
        select(ParkingSession).where(
            ParkingSession.plate == plate,
            ParkingSession.status.in_(ACTIVE_SESSION_STATUSES),
        )
    )
    if session is None:
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "code": "sesion_no_encontrada",
                "message": f"No existe una sesión activa para la placa {plate}; barrera bloqueada",
            },
        )

    resolved_type, owner_name = resolve_plate_authorization(db, plate)
    session.user_type = resolved_type

    session.exit_qr_raw = qr_text[:255]
    if session.exit_requested_at is None:
        session.exit_requested_at = now
    duration_minutes = calculate_duration_minutes(session.entry_at, session.exit_requested_at)
    session.duration_minutes = duration_minutes

    space_code = session.space.code if session.space else None
    mode = OperationMode.DEMO.value if (is_simulation or session.operation_mode == OperationMode.DEMO.value) else OperationMode.REAL.value

    if session.user_type == VehicleUserType.SPECIAL.value:
        payment = db.scalar(select(Payment).where(Payment.session_id == session.id))
        if payment is None:
            payment = Payment(
                session_id=session.id,
                plate=session.plate,
                space_code=space_code,
                duration_minutes=duration_minutes,
                hourly_rate_bs=0.0,
                amount_bs=0.0,
                currency=cfg.currency,
                status=PaymentStatus.EXEMPT.value,
                operation_mode=mode,
                confirmed_at=now,
                confirmed_by="Acceso especial",
            )
            db.add(payment)
        session.status = SessionStatus.EXIT_AUTHORIZED.value
        order = queue_barrier_command(
            db,
            BarrierCommandName.OPEN_EXIT.value,
            mode=mode,
            session_id=session.id,
            detail=f"Salida automática autorizada (acceso especial {plate})",
        )
        db.commit()
        db.refresh(session)
        db.refresh(order)
        return session, order, f"Acceso especial confirmado para {plate}; salida autorizada"

    payment = db.scalar(select(Payment).where(Payment.session_id == session.id))
    if payment is None:
        amount_bs = calculate_visitor_amount_bs(duration_minutes, cfg)
        payment = Payment(
            session_id=session.id,
            plate=session.plate,
            space_code=space_code,
            duration_minutes=duration_minutes,
            hourly_rate_bs=cfg.hourly_rate_bs,
            amount_bs=amount_bs,
            currency=cfg.currency,
            status=PaymentStatus.PENDING.value,
            operation_mode=mode,
        )
        db.add(payment)
    elif payment.status == PaymentStatus.PAID.value:
        session.status = SessionStatus.EXIT_AUTHORIZED.value
        db.commit()
        db.refresh(session)
        return session, None, f"Pago ya confirmado para {plate}"

    session.status = SessionStatus.WAITING_PAYMENT.value
    db.commit()
    db.refresh(session)
    return (
        session,
        None,
        f"Cobro pendiente para {plate}: {payment.amount_bs:.2f} {payment.currency} ({duration_minutes} min)",
    )


def confirm_payment_and_authorize_exit(
    db: Session,
    payment_id: int,
    confirmed_by: str,
) -> tuple[Payment, BarrierCommand]:
    payment = db.get(Payment, payment_id)
    if payment is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "pago_no_encontrado", "message": "Registro de pago no encontrado"},
        )
    if payment.status == PaymentStatus.PAID.value:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={"code": "pago_ya_confirmado", "message": "Este pago ya fue confirmado anteriormente"},
        )
    if payment.status == PaymentStatus.EXEMPT.value:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={"code": "pago_exento", "message": "Este vehículo tiene acceso especial exento de cobro"},
        )

    now = datetime.now(timezone.utc)
    payment.status = PaymentStatus.PAID.value
    payment.confirmed_at = now
    payment.confirmed_by = confirmed_by

    session = db.get(ParkingSession, payment.session_id)
    session.status = SessionStatus.EXIT_AUTHORIZED.value

    order = queue_barrier_command(
        db,
        BarrierCommandName.OPEN_EXIT.value,
        mode=session.operation_mode,
        session_id=session.id,
        detail=f"Pago confirmado ({payment.amount_bs:.2f} {payment.currency}) para {payment.plate}",
    )
    db.commit()
    db.refresh(payment)
    db.refresh(order)
    return payment, order


def finalize_exit_session(db: Session, session_id: int) -> ParkingSession:
    session = db.get(ParkingSession, session_id)
    if session is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "sesion_no_encontrada", "message": "Sesión no encontrada"},
        )
    if session.status == SessionStatus.FINISHED.value:
        return session
    if session.status != SessionStatus.EXIT_AUTHORIZED.value:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                "code": "salida_no_autorizada",
                "message": "No se puede finalizar la salida sin autorización/pago confirmado",
            },
        )

    now = datetime.now(timezone.utc)
    session.exit_at = now
    session.status = SessionStatus.FINISHED.value
    if session.duration_minutes is None:
        session.duration_minutes = calculate_duration_minutes(session.entry_at, now)

    if session.space_id is not None:
        space = db.get(Space, session.space_id)
        if space is not None:
            still_held = db.scalar(
                select(ParkingSession).where(
                    ParkingSession.space_id == space.id,
                    ParkingSession.id != session.id,
                    ParkingSession.status.in_(ACTIVE_SESSION_STATUSES),
                )
            )
            if still_held is None:
                space.logical_state = LogicalState.AVAILABLE

    db.commit()
    db.refresh(session)
    return session


def get_or_create_demo_device(db: Session) -> Device:
    demo_id = "demo-simulador"
    device = db.scalar(select(Device).where(Device.identifier == demo_id))
    if device is None:
        device = Device(
            identifier=demo_id,
            name="Simulador Modo Demostración (NO HARDWARE)",
            key_hash=hash_device_key("demo-simulador-solo-interno"),
            active=False,
        )
        db.add(device)
        db.flush()
    return device


def simulate_sensor_reading_demo(
    db: Session,
    settings: Settings,
    space_id: int,
    distance_cm: float | None,
    valid_reading: bool,
) -> Space:
    cfg = get_or_create_system_config(db)
    if cfg.operation_mode != OperationMode.DEMO.value:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                "code": "solo_modo_demo",
                "message": "La simulación de sensores solo está habilitada en MODO DEMOSTRACIÓN",
            },
        )

    space = db.get(Space, space_id)
    if space is None or not space.sensor_installed:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "espacio_no_habilitado", "message": "El espacio no está habilitado"},
        )

    now = datetime.now(timezone.utc)
    demo_device = get_or_create_demo_device(db)
    previous_state = space.physical_state
    if not valid_reading or distance_cm is None:
        calculated = PhysicalState.UNKNOWN
        distance_val = None
    elif space.occupied_threshold_cm is not None and distance_cm < space.occupied_threshold_cm:
        calculated = PhysicalState.OCCUPIED
        distance_val = distance_cm
    else:
        calculated = PhysicalState.FREE
        distance_val = distance_cm

    reading = SensorReading(
        space_id=space.id,
        device_id=demo_device.id,
        distance_cm=distance_val,
        presence=(calculated == PhysicalState.OCCUPIED) if valid_reading else None,
        valid_reading=valid_reading,
        measured_at=now,
        recorded_at=now,
        received_at=now,
        idempotency_key=f"demo-{space.id}-{int(now.timestamp() * 1000000)}",
    )
    db.add(reading)

    space.last_reading_at = now
    space.distance_cm = distance_val
    space.physical_state = calculated
    space.state = calculated.value
    space.updated_at_report = now

    sync_space_transition(db, space, previous_state, calculated)
    db.commit()
    db.refresh(space)
    return space


def build_operations_dashboard(db: Session, settings: Settings) -> dict:
    now = datetime.now(timezone.utc)
    cfg = get_or_create_system_config(db)
    cameras = ensure_camera_rows(db)
    enabled_spaces = get_enabled_spaces(db)
    disabled_spaces = list(
        db.scalars(
            select(Space.code)
            .where(Space.sensor_installed.is_(False))
            .order_by(Space.proximity_order)
        ).all()
    )

    active_sessions = list(
        db.scalars(
            select(ParkingSession)
            .where(ParkingSession.status.in_(ACTIVE_SESSION_STATUSES))
            .order_by(ParkingSession.entry_at.desc())
        ).all()
    )
    recent_sessions = list(
        db.scalars(
            select(ParkingSession)
            .order_by(ParkingSession.entry_at.desc())
            .limit(25)
        ).all()
    )

    session_by_space = {}
    for s in active_sessions:
        if s.space_id is not None and s.space_id not in session_by_space:
            session_by_space[s.space_id] = s

    free_count = 0
    occupied_count = 0
    no_reading_count = 0
    enabled_summaries = []
    for sp in enabled_spaces:
        fresh = is_reading_fresh(sp, settings, now)
        effective = sp.physical_state if fresh else PhysicalState.UNKNOWN
        if effective == PhysicalState.FREE:
            free_count += 1
        elif effective == PhysicalState.OCCUPIED:
            occupied_count += 1
        else:
            no_reading_count += 1

        linked = (
            session_by_space.get(sp.id)
            if effective == PhysicalState.OCCUPIED
            else None
        )
        parked_minutes = (
            calculate_duration_minutes(linked.entry_at, now)
            if linked is not None
            else None
        )
        enabled_summaries.append(
            {
                "id": sp.id,
                "codigo": sp.code,
                "estado_fisico": effective.value,
                "estado_logico": sp.logical_state.value,
                "distancia_cm": sp.distance_cm if fresh else None,
                "umbral_ocupado_cm": sp.occupied_threshold_cm,
                "lectura_vigente": fresh,
                "ultima_lectura_en": ensure_aware(sp.last_reading_at),
                "placa_asociada": linked.plate if linked else None,
                "sesion_id": linked.id if linked else None,
                "hora_entrada": ensure_aware(linked.entry_at) if linked else None,
                "tiempo_estacionado_minutos": parked_minutes,
            }
        )

    start_utc, end_utc = current_day_utc_bounds(settings.statistics_timezone, now)
    today_income_bs = (
        db.scalar(
            select(func.coalesce(func.sum(Payment.amount_bs), 0.0)).where(
                Payment.status == PaymentStatus.PAID.value,
                Payment.confirmed_at >= start_utc,
                Payment.confirmed_at <= end_utc,
            )
        )
        or 0.0
    )
    entries_today = (
        db.scalar(
            select(func.count(EntryEvent.id)).where(
                EntryEvent.occurred_at >= start_utc,
                EntryEvent.occurred_at <= end_utc,
            )
        )
        or 0
    )

    pending_payments = list(
        db.scalars(
            select(Payment)
            .where(Payment.status == PaymentStatus.PENDING.value)
            .order_by(Payment.created_at.desc())
        ).all()
    )
    payment_history = list(
        db.scalars(
            select(Payment)
            .order_by(Payment.created_at.desc())
            .limit(30)
        ).all()
    )
    special_accesses = list(
        db.scalars(
            select(SpecialAccess)
            .where(SpecialAccess.active.is_(True))
            .order_by(SpecialAccess.plate.asc())
        ).all()
    )
    barrier_orders = list(
        db.scalars(
            select(BarrierCommand)
            .order_by(BarrierCommand.id.desc())
            .limit(20)
        ).all()
    )
    devices = list(
        db.scalars(
            select(Device)
            .where(Device.identifier != "demo-simulador")
            .order_by(Device.identifier.asc())
        ).all()
    )

    return {
        "configuracion": cfg,
        "total_habilitados": len(enabled_spaces),
        "libres": free_count,
        "ocupados": occupied_count,
        "sin_lectura": no_reading_count,
        "vehiculos_dentro": len(active_sessions),
        "ingresos_hoy_bs": round(float(today_income_bs), 2),
        "entradas_ir_hoy": int(entries_today),
        "espacios_habilitados": enabled_summaries,
        "espacios_fuera_servicio": disabled_spaces,
        "sesiones_activas": active_sessions,
        "sesiones_recientes": recent_sessions,
        "pagos_pendientes": pending_payments,
        "pagos_historial": payment_history,
        "accesos_especiales": special_accesses,
        "camaras": cameras,
        "ordenes_barrera": barrier_orders,
        "dispositivos": [
            {
                "identificador": d.identifier,
                "nombre": d.name,
                "activo": d.activo if hasattr(d, "activo") else d.active,
                "ultima_comunicacion_en": ensure_aware(d.last_seen_at),
                "en_linea": (
                    d.last_seen_at is not None
                    and ensure_aware(d.last_seen_at) >= now - timedelta(seconds=30)
                ),
            }
            for d in devices
        ],
    }


def get_today_hourly_occupancy(
    db: Session,
    settings: Settings,
    now: datetime | None = None,
) -> dict:
    """Calcula la línea de tiempo horaria de ocupación e ingresos del día actual (00:00 a hora actual)."""
    zone = ZoneInfo(settings.statistics_timezone)
    ref_utc = (now or datetime.now(timezone.utc)).astimezone(timezone.utc)
    ref_local = ref_utc.astimezone(zone)
    start_local = datetime.combine(ref_local.date(), dt_time.min, tzinfo=zone)
    start_utc = start_local.astimezone(timezone.utc)

    enabled_spaces = get_enabled_spaces(db)
    enabled_ids = {sp.id for sp in enabled_spaces}
    capacidad_total = len(enabled_spaces)

    sessions = list(
        db.scalars(
            select(ParkingSession).where(
                ParkingSession.entry_at <= ref_utc,
                or_(ParkingSession.exit_at.is_(None), ParkingSession.exit_at >= start_utc),
            )
        ).all()
    )
    windows = [
        (
            ensure_aware(s.entry_at).astimezone(zone),
            ensure_aware(s.exit_at).astimezone(zone) if s.exit_at else ref_local,
        )
        for s in sessions
    ]

    sensor_spaces_by_hour: dict[int, set[int]] = {}
    if enabled_ids:
        occupied_readings = db.execute(
            select(SensorReading.space_id, SensorReading.recorded_at).where(
                SensorReading.recorded_at >= start_utc,
                SensorReading.recorded_at <= ref_utc,
                SensorReading.presence.is_(True),
                SensorReading.space_id.in_(enabled_ids),
            )
        ).all()
        for space_id, rec_at in occupied_readings:
            rec_local = ensure_aware(rec_at).astimezone(zone)
            if rec_local.date() == ref_local.date():
                sensor_spaces_by_hour.setdefault(rec_local.hour, set()).add(space_id)

    puntos = []
    for hour in range(0, ref_local.hour + 1):
        h_start = start_local + timedelta(hours=hour)
        h_end = min(ref_local, h_start + timedelta(hours=1))

        ingresos = sum(
            1
            for entry_local, _ in windows
            if entry_local.date() == ref_local.date() and entry_local.hour == hour
        )

        active_at_start = 0
        events = []
        for entry_local, exit_local in windows:
            if exit_local < h_start or entry_local > h_end:
                continue
            if entry_local <= h_start and (exit_local > h_start or hour == ref_local.hour):
                active_at_start += 1
            elif h_start < entry_local <= h_end:
                events.append((entry_local, 1))
            if h_start < exit_local < h_end:
                events.append((exit_local, -1))

        events.sort(key=lambda item: (item[0], item[1]))
        current = active_at_start
        session_peak = current
        for _, delta in events:
            current += delta
            if current > session_peak:
                session_peak = current

        sensor_peak = len(sensor_spaces_by_hour.get(hour, ()))
        raw_peak = max(session_peak, sensor_peak)
        ocupados_max = min(capacidad_total, raw_peak) if capacidad_total > 0 else raw_peak
        ocupacion_pct = min(100, round((ocupados_max / capacidad_total) * 100)) if capacidad_total > 0 else 0

        puntos.append(
            {
                "hora": f"{hour:02d}:00",
                "hora_num": hour,
                "ingresos": ingresos,
                "ocupados_max": ocupados_max,
                "ocupacion_pct": ocupacion_pct,
            }
        )

    active_points = [p for p in puntos if p["ocupados_max"] > 0 or p["ingresos"] > 0]
    hora_pico = (
        max(active_points, key=lambda p: (p["ocupados_max"], p["ingresos"], p["hora_num"]))
        if active_points
        else None
    )

    return {
        "fecha": ref_local.date().isoformat(),
        "zona_horaria": settings.statistics_timezone,
        "capacidad_total": capacidad_total,
        "hora_pico": hora_pico,
        "puntos": puntos,
    }
