from datetime import datetime, timedelta, timezone
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.api.dependencies import AuthenticatedDevice, DatabaseSession
from app.core.config import Settings, get_settings
from app.models.sensor_reading import SensorReading
from app.models.space import PhysicalState, Space
from app.schemas.reading import ReadingCreate, ReadingResponse
from app.services.parking_ops import sync_space_transition
from app.services.spaces import ensure_aware, is_reading_fresh

router = APIRouter(prefix="/lecturas", tags=["lecturas"])


def reading_response(reading: SensorReading, state: PhysicalState, duplicate: bool) -> ReadingResponse:
    return ReadingResponse(
        id=reading.id,
        id_espacio=reading.space_id,
        estado_fisico=state,
        valor_distancia_cm=reading.distance_cm,
        lectura_valida=reading.valid_reading,
        medida_en=ensure_aware(reading.measured_at),
        recibida_en=ensure_aware(reading.received_at),
        duplicada=duplicate,
    )


@router.post("", response_model=ReadingResponse, status_code=status.HTTP_201_CREATED)
def create_reading(
    payload: ReadingCreate,
    db: DatabaseSession,
    device: AuthenticatedDevice,
    settings: Annotated[Settings, Depends(get_settings)],
) -> ReadingResponse:
    now = datetime.now(timezone.utc)
    device.last_seen_at = now
    db.commit()

    measured_at = ensure_aware(payload.timestamp)
    if measured_at > now + timedelta(seconds=settings.max_clock_skew_seconds):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail={"code": "timestamp_invalido", "message": "El timestamp está demasiado adelantado"},
        )

    effective_key = payload.clave_idempotencia
    duplicate = db.scalar(
        select(SensorReading).where(
            SensorReading.device_id == device.id,
            SensorReading.idempotency_key == effective_key,
        )
    )
    if duplicate is not None:
        if abs((measured_at - ensure_aware(duplicate.measured_at)).total_seconds()) <= 5:
            space = db.get(Space, duplicate.space_id)
            state = space.physical_state if is_reading_fresh(space, settings, now) else PhysicalState.UNKNOWN
            return reading_response(duplicate, state, True)
        effective_key = f"{payload.clave_idempotencia[:88]}@{int(measured_at.timestamp())}"
        duplicate_with_ts = db.scalar(
            select(SensorReading).where(
                SensorReading.device_id == device.id,
                SensorReading.idempotency_key == effective_key,
            )
        )
        if duplicate_with_ts is not None:
            space = db.get(Space, duplicate_with_ts.space_id)
            state = space.physical_state if is_reading_fresh(space, settings, now) else PhysicalState.UNKNOWN
            return reading_response(duplicate_with_ts, state, True)

    space = db.get(Space, payload.id_espacio)
    if space is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "espacio_no_encontrado", "message": "El espacio indicado no existe"},
        )
    if not space.sensor_installed:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={"code": "sensor_no_instalado", "message": "El espacio no tiene un sensor físico instalado"},
        )
    if payload.valor_distancia_cm is not None and not (
        0 < payload.valor_distancia_cm <= settings.max_sensor_distance_cm
    ):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail={"code": "distancia_invalida", "message": "La distancia está fuera del rango permitido"},
        )

    if not payload.lectura_valida or payload.valor_distancia_cm is None:
        calculated_state = PhysicalState.UNKNOWN
    elif space.occupied_threshold_cm is None:
        calculated_state = PhysicalState.UNKNOWN
    elif payload.valor_distancia_cm < space.occupied_threshold_cm:
        calculated_state = PhysicalState.OCCUPIED
    else:
        calculated_state = PhysicalState.FREE

    reading = SensorReading(
        space_id=space.id,
        device_id=device.id,
        distance_cm=payload.valor_distancia_cm,
        presence=(calculated_state == PhysicalState.OCCUPIED) if payload.lectura_valida else None,
        valid_reading=payload.lectura_valida,
        measured_at=measured_at,
        recorded_at=measured_at,
        received_at=now,
        idempotency_key=effective_key,
    )
    db.add(reading)
    current_reading_at = ensure_aware(space.last_reading_at)
    is_newest = current_reading_at is None or measured_at >= current_reading_at
    is_fresh = measured_at >= now - timedelta(seconds=settings.sensor_reading_fresh_seconds)
    if is_newest:
        previous_state = space.physical_state if is_reading_fresh(space, settings, now) else PhysicalState.UNKNOWN
        new_state = calculated_state if is_fresh else PhysicalState.UNKNOWN
        space.last_reading_at = measured_at
        space.distance_cm = payload.valor_distancia_cm if payload.lectura_valida else None
        space.physical_state = new_state
        space.state = space.physical_state.value
        space.updated_at_report = now
        sync_space_transition(db, space, previous_state, new_state)

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        existing = db.scalar(
            select(SensorReading).where(
                SensorReading.device_id == device.id,
                SensorReading.idempotency_key == effective_key,
            )
        )
        if existing is None:
            raise
        existing_space = db.get(Space, existing.space_id)
        return reading_response(existing, existing_space.physical_state, True)
    db.refresh(reading)
    response_state = space.physical_state if is_reading_fresh(space, settings, now) else PhysicalState.UNKNOWN
    return reading_response(reading, response_state, False)
