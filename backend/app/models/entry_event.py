import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base


class EntryEvent(Base):
    __tablename__ = "eventos_entrada"
    __table_args__ = (
        UniqueConstraint(
            "dispositivo_id",
            "clave_idempotencia",
            name="uq_evento_entrada_dispositivo_idempotencia",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    device_id: Mapped[uuid.UUID] = mapped_column(
        "dispositivo_id",
        UUID(as_uuid=True),
        ForeignKey("dispositivos.id", ondelete="RESTRICT"),
        nullable=False,
    )
    occurred_at: Mapped[datetime] = mapped_column(
        "ocurrido_en", DateTime(timezone=True), index=True, nullable=False
    )
    received_at: Mapped[datetime] = mapped_column(
        "recibido_en", DateTime(timezone=True), nullable=False
    )
    idempotency_key: Mapped[str] = mapped_column(
        "clave_idempotencia", String(100), nullable=False
    )

    device = relationship("Device", back_populates="entry_events")
