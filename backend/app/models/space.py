from datetime import datetime
from enum import StrEnum

from sqlalchemy import Boolean, CheckConstraint, DateTime, Enum, Float, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin


class PhysicalState(StrEnum):
    FREE = "libre"
    OCCUPIED = "ocupado"
    UNKNOWN = "desconocido"
    OUT_OF_SERVICE = "fuera_de_servicio"


class LogicalState(StrEnum):
    AVAILABLE = "disponible"
    RESERVED = "reservado"
    ASSIGNED = "asignado"


class Space(TimestampMixin, Base):
    __tablename__ = "espacios"
    __table_args__ = (
        CheckConstraint(
            "umbral_ocupado_cm IS NULL OR umbral_ocupado_cm > 0",
            name="umbral_ocupado_positivo",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    code: Mapped[str] = mapped_column("codigo", String(10), unique=True, nullable=False)
    physical_state: Mapped[PhysicalState] = mapped_column(
        "estado_fisico",
        Enum(PhysicalState, name="estado_fisico", native_enum=False, values_callable=lambda x: [e.value for e in x]),
        default=PhysicalState.UNKNOWN,
        nullable=False,
    )
    logical_state: Mapped[LogicalState] = mapped_column(
        "estado_logico",
        Enum(LogicalState, name="estado_logico", native_enum=False, values_callable=lambda x: [e.value for e in x]),
        default=LogicalState.AVAILABLE,
        nullable=False,
    )
    distance_cm: Mapped[float | None] = mapped_column("distancia_cm", Float)
    state: Mapped[str] = mapped_column("estado", String(25), default="desconocido", nullable=False)
    updated_at_report: Mapped[datetime] = mapped_column(
        "actualizado_en", DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    occupied_threshold_cm: Mapped[float | None] = mapped_column("umbral_ocupado_cm", Float)
    sensor_installed: Mapped[bool] = mapped_column(
        "sensor_instalado", Boolean, default=False, nullable=False
    )
    physical_sensor_number: Mapped[int | None] = mapped_column(
        "numero_sensor_fisico", Integer
    )
    trig_gpio: Mapped[int | None] = mapped_column(Integer)
    echo_gpio: Mapped[int | None] = mapped_column(Integer)
    red_led_gpio: Mapped[int | None] = mapped_column("led_rojo_gpio", Integer)
    green_led_gpio: Mapped[int | None] = mapped_column("led_verde_gpio", Integer)
    proximity_order: Mapped[int] = mapped_column(
        "orden_proximidad", Integer, unique=True, nullable=False
    )
    last_reading_at: Mapped[datetime | None] = mapped_column(
        "ultima_lectura_en", DateTime(timezone=True)
    )

    readings = relationship("SensorReading", back_populates="space")
