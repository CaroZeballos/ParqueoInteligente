from datetime import datetime, timedelta, timezone
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.api.dependencies import AuthenticatedDevice, DatabaseSession
from app.core.config import Settings, get_settings
from app.models.parking_ops import (
    BarrierCommand,
    BarrierCommandName,
    BarrierCommandStatus,
    BarrierGate,
    ExitEvent,
    OperationMode,
    ParkingSession,
    Payment,
    SessionStatus,
    SpecialAccess,
)
from app.models.space import Space
from app.schemas.parking_ops import (
    BarrierCommandConfirm,
    BarrierCommandCreate,
    BarrierCommandResponse,
    CameraStatusResponse,
    CameraStatusUpdate,
    DemoIRSimRequest,
    DemoSensorSimRequest,
    EnabledSpaceSummary,
    ExitEventCreate,
    OperationsDashboardResponse,
    PaymentConfirmRequest,
    PaymentResponse,
    QRProcessResponse,
    QRScanRequest,
    SessionResponse,
    SpaceAssignmentRequest,
    SpecialAccessCreate,
    SpecialAccessResponse,
    SystemConfigResponse,
    SystemConfigUpdate,
    TodayHourlyOccupancyResponse,
)
from app.services.parking_ops import (
    assign_session_to_space,
    build_operations_dashboard,
    confirm_payment_and_authorize_exit,
    ensure_camera_rows,
    finalize_exit_session,
    get_or_create_system_config,
    get_today_hourly_occupancy,
    normalize_plate,
    process_entry_qr,
    process_exit_qr,
    queue_barrier_command,
    record_camera_activity,
    simulate_sensor_reading_demo,
)
from app.services.spaces import ensure_aware

router = APIRouter(prefix="/operacion", tags=["operacion"])


def to_payment_response(payment: Payment) -> PaymentResponse:
    entry_at = payment.session.entry_at if payment.session else None
    return PaymentResponse(
        id=payment.id,
        sesion_id=payment.session_id,
        placa=payment.plate,
        espacio_codigo=payment.space_code,
        tiempo_minutos=payment.duration_minutes,
        tarifa_hora_bs=payment.hourly_rate_bs,
        monto_bs=payment.amount_bs,
        moneda=payment.currency,
        estado=payment.status,
        modo_operacion=payment.operation_mode,
        hora_entrada=ensure_aware(entry_at),
        confirmado_en=ensure_aware(payment.confirmed_at),
        confirmado_por=payment.confirmed_by,
        created_at=ensure_aware(payment.created_at),
    )


def to_session_response(session: ParkingSession) -> SessionResponse:
    owner_name = session.vehicle.user.name if (session.vehicle and session.vehicle.user) else None
    return SessionResponse(
        id=session.id,
        placa=session.plate,
        propietario_nombre=owner_name,
        espacio_id=session.space_id,
        espacio_codigo=session.space.code if session.space else None,
        tipo_usuario=session.user_type,
        estado=session.status,
        modo_operacion=session.operation_mode,
        hora_entrada=ensure_aware(session.entry_at),
        hora_solicitud_salida=ensure_aware(session.exit_requested_at),
        hora_salida=ensure_aware(session.exit_at),
        tiempo_minutos=session.duration_minutes,
        requiere_confirmacion_espacio=session.requires_space_confirmation,
        asignacion_manual=session.manual_assignment,
        pago=to_payment_response(session.payment) if session.payment else None,
    )


def to_barrier_response(order: BarrierCommand) -> BarrierCommandResponse:
    return BarrierCommandResponse(
        id=order.id,
        puerta=order.gate,
        comando=order.command,
        sesion_id=order.session_id,
        estado=order.status,
        modo_operacion=order.operation_mode,
        detalle=order.detail,
        creado_en=ensure_aware(order.created_at),
        confirmado_en=ensure_aware(order.confirmed_at),
    )


def to_camera_response(cam) -> CameraStatusResponse:
    return CameraStatusResponse(
        codigo=cam.code,
        conectada=cam.connected,
        origen=cam.source,
        ultima_placa=cam.last_plate,
        ultimo_error=cam.last_error,
        ultima_lectura_en=ensure_aware(cam.last_read_at),
        ultimo_latido_en=ensure_aware(cam.last_heartbeat_at),
    )


def to_config_response(cfg) -> SystemConfigResponse:
    return SystemConfigResponse(
        modo_operacion=cfg.operation_mode,
        tarifa_por_hora_bs=cfg.hourly_rate_bs,
        fraccion_cobro_minutos=cfg.billing_fraction_minutes,
        minutos_gracia=cfg.grace_minutes,
        moneda=cfg.currency,
        ir_entrada_detectado=cfg.entry_ir_detected,
        ir_salida_detectado=cfg.exit_ir_detected,
        ir_actualizado_en=ensure_aware(cfg.ir_updated_at),
    )


@router.get("/estado", response_model=OperationsDashboardResponse)
def get_operations_state(
    db: DatabaseSession,
    settings: Annotated[Settings, Depends(get_settings)],
) -> OperationsDashboardResponse:
    data = build_operations_dashboard(db, settings)
    return OperationsDashboardResponse(
        configuracion=to_config_response(data["configuracion"]),
        total_habilitados=data["total_habilitados"],
        libres=data["libres"],
        ocupados=data["ocupados"],
        sin_lectura=data["sin_lectura"],
        vehiculos_dentro=data["vehiculos_dentro"],
        ingresos_hoy_bs=data["ingresos_hoy_bs"],
        entradas_ir_hoy=data["entradas_ir_hoy"],
        espacios_habilitados=[EnabledSpaceSummary(**e) for e in data["espacios_habilitados"]],
        espacios_fuera_servicio=data["espacios_fuera_servicio"],
        sesiones_activas=[to_session_response(s) for s in data["sesiones_activas"]],
        sesiones_recientes=[to_session_response(s) for s in data["sesiones_recientes"]],
        pagos_pendientes=[to_payment_response(p) for p in data["pagos_pendientes"]],
        pagos_historial=[to_payment_response(p) for p in data["pagos_historial"]],
        accesos_especiales=[
            SpecialAccessResponse(
                id=a.id,
                placa=a.plate,
                nombre_titular=a.holder_name,
                categoria=a.category,
                activo=a.active,
                notas=a.notes,
                created_at=ensure_aware(a.created_at),
            )
            for a in data["accesos_especiales"]
        ],
        camaras=[to_camera_response(c) for c in data["camaras"]],
        ordenes_barrera=[to_barrier_response(b) for b in data["ordenes_barrera"]],
        dispositivos=data["dispositivos"],
    )


@router.patch("/configuracion", response_model=SystemConfigResponse)
def update_system_config(
    payload: SystemConfigUpdate,
    db: DatabaseSession,
) -> SystemConfigResponse:
    cfg = get_or_create_system_config(db)
    if payload.modo_operacion is not None:
        cfg.operation_mode = payload.modo_operacion
    if payload.tarifa_por_hora_bs is not None:
        cfg.hourly_rate_bs = round(payload.tarifa_por_hora_bs, 2)
    if payload.fraccion_cobro_minutos is not None:
        cfg.billing_fraction_minutes = payload.fraccion_cobro_minutos
    if payload.minutos_gracia is not None:
        cfg.grace_minutes = payload.minutos_gracia
    db.commit()
    db.refresh(cfg)
    return to_config_response(cfg)


@router.post("/camaras/estado", response_model=CameraStatusResponse)
def update_camera_status(
    payload: CameraStatusUpdate,
    db: DatabaseSession,
) -> CameraStatusResponse:
    origin = payload.origen if payload.conectada else "DESCONECTADA"
    cam = record_camera_activity(
        db,
        gate_code=payload.codigo,
        origin=origin,
        error_message=payload.ultimo_error,
    )
    cam.connected = payload.conectada
    db.commit()
    db.refresh(cam)
    return to_camera_response(cam)


@router.get("/camaras", response_model=list[CameraStatusResponse])
def list_cameras(db: DatabaseSession) -> list[CameraStatusResponse]:
    cams = ensure_camera_rows(db)
    db.commit()
    return [to_camera_response(c) for c in cams]


@router.post("/entrada/qr", response_model=QRProcessResponse, status_code=status.HTTP_201_CREATED)
def scan_entry_qr(
    payload: QRScanRequest,
    db: DatabaseSession,
    settings: Annotated[Settings, Depends(get_settings)],
) -> QRProcessResponse:
    session, order = process_entry_qr(
        db=db,
        settings=settings,
        qr_text=payload.qr_texto,
        origin=payload.origen,
        is_simulation=payload.es_simulacion,
    )
    owner_tag = f" · {session.vehicle.user.name}" if (session.vehicle and session.vehicle.user) else ""
    return QRProcessResponse(
        sesion=to_session_response(session),
        orden_barrera=to_barrier_response(order),
        mensaje=f"Ingreso autorizado para {session.plate} ({session.user_type}{owner_tag})",
    )


@router.post("/sesiones/{session_id}/asignar-espacio", response_model=SessionResponse)
def assign_space(
    session_id: int,
    payload: SpaceAssignmentRequest,
    db: DatabaseSession,
) -> SessionResponse:
    session = assign_session_to_space(db, session_id=session_id, space_id=payload.espacio_id)
    return to_session_response(session)


@router.post("/salida/qr", response_model=QRProcessResponse)
def scan_exit_qr(
    payload: QRScanRequest,
    db: DatabaseSession,
) -> QRProcessResponse:
    session, order, message = process_exit_qr(
        db=db,
        qr_text=payload.qr_texto,
        origin=payload.origen,
        is_simulation=payload.es_simulacion,
    )
    return QRProcessResponse(
        sesion=to_session_response(session),
        orden_barrera=to_barrier_response(order) if order else None,
        mensaje=message,
    )


@router.post("/salida/finalizar/{session_id}", response_model=SessionResponse)
def finish_exit(
    session_id: int,
    db: DatabaseSession,
) -> SessionResponse:
    session = finalize_exit_session(db, session_id=session_id)
    return to_session_response(session)


@router.post("/pagos/{payment_id}/confirmar", response_model=QRProcessResponse)
def confirm_payment(
    payment_id: int,
    payload: PaymentConfirmRequest,
    db: DatabaseSession,
) -> QRProcessResponse:
    payment, order = confirm_payment_and_authorize_exit(
        db=db,
        payment_id=payment_id,
        confirmed_by=payload.confirmado_por,
    )
    session = db.get(ParkingSession, payment.session_id)
    return QRProcessResponse(
        sesion=to_session_response(session),
        orden_barrera=to_barrier_response(order),
        mensaje=f"Pago confirmado ({payment.amount_bs:.2f} {payment.currency}); barrera de salida autorizada",
    )


@router.get("/accesos-especiales", response_model=list[SpecialAccessResponse])
def list_special_accesses(db: DatabaseSession) -> list[SpecialAccessResponse]:
    rows = db.scalars(
        select(SpecialAccess)
        .where(SpecialAccess.active.is_(True))
        .order_by(SpecialAccess.plate.asc())
    ).all()
    return [
        SpecialAccessResponse(
            id=r.id,
            placa=r.plate,
            nombre_titular=r.holder_name,
            categoria=r.category,
            activo=r.active,
            notas=r.notes,
            created_at=ensure_aware(r.created_at),
        )
        for r in rows
    ]


@router.post("/accesos-especiales", response_model=SpecialAccessResponse, status_code=status.HTTP_201_CREATED)
def add_special_access(
    payload: SpecialAccessCreate,
    db: DatabaseSession,
) -> SpecialAccessResponse:
    plate = normalize_plate(payload.placa)
    existing = db.scalar(select(SpecialAccess).where(SpecialAccess.plate == plate))
    if existing is not None:
        if existing.active:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={"code": "placa_ya_autorizada", "message": f"La placa {plate} ya está en acceso especial"},
            )
        existing.active = True
        existing.holder_name = payload.nombre_titular.strip()
        existing.category = payload.categoria
        existing.notes = payload.notas
        db.commit()
        db.refresh(existing)
        row = existing
    else:
        row = SpecialAccess(
            plate=plate,
            holder_name=payload.nombre_titular.strip(),
            category=payload.categoria,
            active=True,
            notes=payload.notas,
        )
        db.add(row)
        db.commit()
        db.refresh(row)

    return SpecialAccessResponse(
        id=row.id,
        placa=row.plate,
        nombre_titular=row.holder_name,
        categoria=row.category,
        activo=row.active,
        notas=row.notes,
        created_at=ensure_aware(row.created_at),
    )


@router.delete("/accesos-especiales/{access_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_special_access(access_id: int, db: DatabaseSession) -> None:
    row = db.get(SpecialAccess, access_id)
    if row is None or not row.active:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "acceso_especial_no_encontrado", "message": "Registro de acceso especial no encontrado"},
        )
    row.active = False
    db.commit()


@router.post("/barreras/comandos", response_model=BarrierCommandResponse, status_code=status.HTTP_201_CREATED)
def issue_barrier_command(
    payload: BarrierCommandCreate,
    db: DatabaseSession,
) -> BarrierCommandResponse:
    cfg = get_or_create_system_config(db)
    if payload.comando == BarrierCommandName.OPEN_EXIT.value and payload.sesion_id is not None:
        session = db.get(ParkingSession, payload.sesion_id)
        if session is None or session.status != SessionStatus.EXIT_AUTHORIZED.value:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={
                    "code": "salida_no_autorizada",
                    "message": "No se puede abrir la salida sin autorización de pago o acceso especial",
                },
            )

    if cfg.operation_mode == OperationMode.REAL.value and not payload.forzar_cierre:
        if payload.comando == BarrierCommandName.CLOSE_ENTRY.value and cfg.entry_ir_detected:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={
                    "code": "paso_no_seguro",
                    "message": "IR de entrada detecta un vehículo; no se cerrará la barrera sobre el vehículo",
                },
            )
        if payload.comando == BarrierCommandName.CLOSE_EXIT.value and cfg.exit_ir_detected:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={
                    "code": "paso_no_seguro",
                    "message": "IR de salida detecta un vehículo; no se cerrará la barrera sobre el vehículo",
                },
            )

    order = queue_barrier_command(
        db,
        command_name=payload.comando,
        mode=cfg.operation_mode,
        session_id=payload.sesion_id,
        detail=f"Orden manual ({cfg.operation_mode})",
    )
    db.commit()
    db.refresh(order)
    return to_barrier_response(order)


@router.get("/barreras/comandos/pendientes", response_model=list[BarrierCommandResponse])
def get_pending_barrier_commands(
    db: DatabaseSession,
    device: AuthenticatedDevice,
) -> list[BarrierCommandResponse]:
    device.last_seen_at = datetime.now(timezone.utc)
    orders = db.scalars(
        select(BarrierCommand)
        .where(BarrierCommand.status == BarrierCommandStatus.PENDING.value)
        .order_by(BarrierCommand.id.asc())
    ).all()
    db.commit()
    return [to_barrier_response(o) for o in orders]


@router.post("/barreras/comandos/{command_id}/confirmar", response_model=BarrierCommandResponse)
def confirm_barrier_command_device(
    command_id: int,
    payload: BarrierCommandConfirm,
    db: DatabaseSession,
    device: AuthenticatedDevice,
) -> BarrierCommandResponse:
    now = datetime.now(timezone.utc)
    device.last_seen_at = now
    order = db.get(BarrierCommand, command_id)
    if order is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "orden_no_encontrada", "message": "Orden de barrera no encontrada"},
        )
    order.status = payload.estado
    order.confirmed_at = now
    if payload.detalle:
        order.detail = payload.detalle
    db.commit()
    db.refresh(order)
    return to_barrier_response(order)


@router.post("/barreras/comandos/{command_id}/simular", response_model=BarrierCommandResponse)
def simulate_barrier_command_demo(
    command_id: int,
    db: DatabaseSession,
) -> BarrierCommandResponse:
    cfg = get_or_create_system_config(db)
    if cfg.operation_mode != OperationMode.DEMO.value:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                "code": "solo_modo_demo",
                "message": "La simulación de barrera solo está permitida en MODO DEMOSTRACIÓN",
            },
        )
    order = db.get(BarrierCommand, command_id)
    if order is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "orden_no_encontrada", "message": "Orden de barrera no encontrada"},
        )
    now = datetime.now(timezone.utc)
    order.status = BarrierCommandStatus.DEMO_SIMULATED.value
    order.confirmed_at = now
    order.detail = (order.detail or order.command) + " [SIMULADO EN DEMO - NO HARDWARE]"
    db.commit()
    db.refresh(order)
    return to_barrier_response(order)


@router.post("/eventos-salida", status_code=status.HTTP_201_CREATED)
def register_exit_ir_event(
    payload: ExitEventCreate,
    db: DatabaseSession,
    device: AuthenticatedDevice,
    settings: Annotated[Settings, Depends(get_settings)],
) -> dict:
    now = datetime.now(timezone.utc)
    device.last_seen_at = now
    cfg = get_or_create_system_config(db)
    cfg.exit_ir_detected = payload.ir_detectado
    cfg.ir_updated_at = now

    occurred_at = ensure_aware(payload.timestamp) if payload.timestamp else now
    if occurred_at > now + timedelta(seconds=settings.max_clock_skew_seconds):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail={"code": "timestamp_invalido", "message": "El timestamp está demasiado adelantado"},
        )

    existing = db.scalar(
        select(ExitEvent).where(
            ExitEvent.device_id == device.id,
            ExitEvent.idempotency_key == payload.clave_idempotencia,
        )
    )
    if existing is not None:
        db.commit()
        return {"id": existing.id, "duplicado": True}

    event = ExitEvent(
        device_id=device.id,
        result="detectado" if payload.ir_detectado else "despejado",
        operation_mode=OperationMode.REAL.value,
        occurred_at=occurred_at,
        received_at=now,
        idempotency_key=payload.clave_idempotencia,
    )
    db.add(event)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        existing = db.scalar(
            select(ExitEvent).where(
                ExitEvent.device_id == device.id,
                ExitEvent.idempotency_key == payload.clave_idempotencia,
            )
        )
        return {"id": existing.id if existing else 0, "duplicado": True}

    db.refresh(event)
    return {"id": event.id, "duplicado": False}


@router.post("/ir-estado")
def update_ir_state_device(
    payload: DemoIRSimRequest,
    db: DatabaseSession,
    device: AuthenticatedDevice,
) -> SystemConfigResponse:
    now = datetime.now(timezone.utc)
    device.last_seen_at = now
    cfg = get_or_create_system_config(db)
    if payload.puerta == BarrierGate.ENTRY.value:
        cfg.entry_ir_detected = payload.detectado
    else:
        cfg.exit_ir_detected = payload.detectado
    cfg.ir_updated_at = now
    db.commit()
    db.refresh(cfg)
    return to_config_response(cfg)


@router.post("/demo/sensor")
def simulate_sensor_demo(
    payload: DemoSensorSimRequest,
    db: DatabaseSession,
    settings: Annotated[Settings, Depends(get_settings)],
) -> dict:
    space = simulate_sensor_reading_demo(
        db=db,
        settings=settings,
        space_id=payload.espacio_id,
        distance_cm=payload.distancia_cm,
        valid_reading=payload.lectura_valida,
    )
    return {
        "codigo": space.code,
        "estado_fisico": space.physical_state.value,
        "distancia_cm": space.distance_cm,
        "modo": "DEMO",
    }


@router.post("/demo/ir", response_model=SystemConfigResponse)
def simulate_ir_demo(
    payload: DemoIRSimRequest,
    db: DatabaseSession,
) -> SystemConfigResponse:
    cfg = get_or_create_system_config(db)
    if cfg.operation_mode != OperationMode.DEMO.value:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                "code": "solo_modo_demo",
                "message": "La simulación de sensor IR solo está permitida en MODO DEMOSTRACIÓN",
            },
        )
    if payload.puerta == BarrierGate.ENTRY.value:
        cfg.entry_ir_detected = payload.detectado
    else:
        cfg.exit_ir_detected = payload.detectado
    cfg.ir_updated_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(cfg)
    return to_config_response(cfg)


@router.get("/ocupacion-hoy", response_model=TodayHourlyOccupancyResponse)
def get_today_occupancy_timeline(
    db: DatabaseSession,
    settings: Annotated[Settings, Depends(get_settings)],
) -> TodayHourlyOccupancyResponse:
    return get_today_hourly_occupancy(db, settings)
