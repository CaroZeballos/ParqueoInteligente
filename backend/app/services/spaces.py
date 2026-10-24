from datetime import datetime, timedelta, timezone

from app.core.config import Settings
from app.models.space import PhysicalState, Space
from app.schemas.space import SpaceResponse


def ensure_aware(value: datetime | None) -> datetime | None:
    if value is None:
        return None
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


def is_reading_fresh(space: Space, settings: Settings, now: datetime | None = None) -> bool:
    last_reading = ensure_aware(space.last_reading_at)
    if not space.sensor_installed or last_reading is None:
        return False
    reference = now or datetime.now(timezone.utc)
    return last_reading >= reference - timedelta(seconds=settings.sensor_reading_fresh_seconds)


def to_space_response(space: Space, settings: Settings) -> SpaceResponse:
    fresh = is_reading_fresh(space, settings)
    effective_state = space.physical_state if fresh else PhysicalState.UNKNOWN
    return SpaceResponse(
        id=space.id,
        codigo=space.code,
        estado_fisico=effective_state,
        estado_logico=space.logical_state,
        distancia_cm=space.distance_cm if fresh else None,
        umbral_ocupado_cm=space.occupied_threshold_cm,
        sensor_instalado=space.sensor_installed,
        numero_sensor_fisico=space.physical_sensor_number,
        trig_gpio=space.trig_gpio,
        echo_gpio=space.echo_gpio,
        led_rojo_gpio=space.red_led_gpio,
        led_verde_gpio=space.green_led_gpio,
        orden_proximidad=space.proximity_order,
        ultima_lectura_en=ensure_aware(space.last_reading_at),
        lectura_vigente=fresh,
    )
