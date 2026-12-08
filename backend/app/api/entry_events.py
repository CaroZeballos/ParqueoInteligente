from datetime import datetime, timedelta, timezone
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

from app.api.dependencies import AuthenticatedDevice, DatabaseSession
from app.core.config import Settings, get_settings
from app.models.entry_event import EntryEvent
from app.schemas.entry_event import EntryEventCreate, EntryEventResponse, StatisticsResponse
from app.services.parking_ops import get_or_create_system_config
from app.services.spaces import ensure_aware
from app.services.statistics import current_day_utc_bounds

router = APIRouter(tags=["entradas"])


def event_response(event: EntryEvent, duplicate: bool) -> EntryEventResponse:
    return EntryEventResponse(
        id=event.id,
        ocurrido_en=ensure_aware(event.occurred_at),
        recibido_en=ensure_aware(event.received_at),
        duplicado=duplicate,
    )


@router.post(
    "/eventos-entrada",
    response_model=EntryEventResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_entry_event(
    payload: EntryEventCreate,
    db: DatabaseSession,
    device: AuthenticatedDevice,
    settings: Annotated[Settings, Depends(get_settings)],
) -> EntryEventResponse:
    now = datetime.now(timezone.utc)
    device.last_seen_at = now
    cfg = get_or_create_system_config(db)
    cfg.entry_ir_detected = True
    cfg.ir_updated_at = now
    db.commit()

    occurred_at = ensure_aware(payload.timestamp) if payload.timestamp else now
    if occurred_at > now + timedelta(seconds=settings.max_clock_skew_seconds):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail={"code": "timestamp_invalido", "message": "El timestamp está demasiado adelantado"},
        )

    existing = db.scalar(
        select(EntryEvent).where(
            EntryEvent.device_id == device.id,
            EntryEvent.idempotency_key == payload.clave_idempotencia,
        )
    )
    if existing is not None:
        return event_response(existing, True)

    event = EntryEvent(
        device_id=device.id,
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
            select(EntryEvent).where(
                EntryEvent.device_id == device.id,
                EntryEvent.idempotency_key == payload.clave_idempotencia,
            )
        )
        if existing is None:
            raise
        return event_response(existing, True)
    db.refresh(event)
    return event_response(event, False)


@router.get("/estadisticas", response_model=StatisticsResponse)
def get_statistics(
    db: DatabaseSession,
    settings: Annotated[Settings, Depends(get_settings)],
) -> StatisticsResponse:
    start_utc, end_utc = current_day_utc_bounds(settings.statistics_timezone)
    count = db.scalar(
        select(func.count(EntryEvent.id)).where(
            EntryEvent.occurred_at >= start_utc,
            EntryEvent.occurred_at <= end_utc,
        )
    )
    return StatisticsResponse(vehiculos_hoy=count or 0)
