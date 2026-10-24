from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.models.space import LogicalState, PhysicalState


class SpaceResponse(BaseModel):
    id: int
    codigo: str
    estado_fisico: PhysicalState
    estado_logico: LogicalState
    distancia_cm: float | None
    umbral_ocupado_cm: float | None
    sensor_instalado: bool
    numero_sensor_fisico: int | None
    trig_gpio: int | None
    echo_gpio: int | None
    led_rojo_gpio: int | None
    led_verde_gpio: int | None
    orden_proximidad: int
    ultima_lectura_en: datetime | None
    lectura_vigente: bool

    model_config = ConfigDict(from_attributes=True)
