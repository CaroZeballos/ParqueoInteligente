import uuid
from datetime import datetime

from sqlalchemy import Boolean, DateTime, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin


class Device(TimestampMixin, Base):
    __tablename__ = "dispositivos"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    identifier: Mapped[str] = mapped_column(
        "identificador", String(100), unique=True, nullable=False
    )
    name: Mapped[str] = mapped_column("nombre", String(100), nullable=False)
    key_hash: Mapped[str] = mapped_column(
        "credencial_hash", String(64), nullable=False
    )
    active: Mapped[bool] = mapped_column("activo", Boolean, default=True, nullable=False)
    last_seen_at: Mapped[datetime | None] = mapped_column(
        "ultima_comunicacion_en", DateTime(timezone=True)
    )

    readings = relationship("SensorReading", back_populates="device")
    entry_events = relationship("EntryEvent", back_populates="device")
