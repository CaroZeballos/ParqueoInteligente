import uuid
from datetime import datetime

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base


class SensorReading(Base):
    __tablename__ = "lecturas_sensores"
    __table_args__ = (
        UniqueConstraint(
            "dispositivo_id", "clave_idempotencia", name="uq_lectura_dispositivo_idempotencia"
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    space_id: Mapped[int] = mapped_column(
        "espacio_id", ForeignKey("espacios.id", ondelete="RESTRICT"), nullable=False
    )
    device_id: Mapped[uuid.UUID] = mapped_column(
        "dispositivo_id", UUID(as_uuid=True), ForeignKey("dispositivos.id", ondelete="RESTRICT"), nullable=False
    )
    distance_cm: Mapped[float | None] = mapped_column("distancia_cm", Float)
    presence: Mapped[bool | None] = mapped_column("presencia", Boolean)
    valid_reading: Mapped[bool] = mapped_column("lectura_valida", Boolean, nullable=False)
    measured_at: Mapped[datetime] = mapped_column(
        "medida_en", DateTime(timezone=True), nullable=False
    )
    recorded_at: Mapped[datetime] = mapped_column(
        "fecha_hora", DateTime(timezone=True), nullable=False
    )
    received_at: Mapped[datetime] = mapped_column(
        "recibida_en", DateTime(timezone=True), nullable=False
    )
    idempotency_key: Mapped[str] = mapped_column(
        "clave_idempotencia", String(100), nullable=False
    )

    space = relationship("Space", back_populates="readings")
    device = relationship("Device", back_populates="readings")
