import uuid
from datetime import datetime

from sqlalchemy import BigInteger, Boolean, DateTime, ForeignKey, Integer, String, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base


class Role(Base):
    __tablename__ = "roles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column("nombre", String(30), unique=True, nullable=False)


class Administrator(Base):
    __tablename__ = "administrador"

    id: Mapped[int] = mapped_column("id_administrador", BigInteger, primary_key=True)
    name: Mapped[str] = mapped_column("nombre", String(100), nullable=False)
    email: Mapped[str] = mapped_column("correo", String(150), unique=True, nullable=False)
    authentication_id: Mapped[uuid.UUID] = mapped_column(
        "id_autenticacion", UUID(as_uuid=True), unique=True, nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        "fecha_creacion", DateTime(), server_default=func.now(), nullable=False
    )
    password_hash: Mapped[str] = mapped_column(String(200), nullable=False)
    role_id: Mapped[int] = mapped_column(ForeignKey("roles.id"), nullable=False)

    role = relationship("Role")


class User(Base):
    __tablename__ = "usuarios"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column("nombre", String(100), nullable=False)
    qr_token: Mapped[str | None] = mapped_column(String(255), unique=True)
    active: Mapped[bool] = mapped_column("activo", Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        "creado_en", DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    email: Mapped[str | None] = mapped_column("correo", String(150), unique=True, nullable=True)
    phone: Mapped[str | None] = mapped_column("telefono", String(30), nullable=True)
    user_type: Mapped[str] = mapped_column(
        "tipo_usuario", String(30), default="VISITANTE", nullable=False
    )
    password_hash: Mapped[str] = mapped_column(String(200), nullable=False)
    role_id: Mapped[int] = mapped_column(ForeignKey("roles.id"), nullable=False)

    role = relationship("Role")
    access_logs = relationship("AccessLog", back_populates="user")
    vehicles = relationship("Vehicle", back_populates="user")


class AccessLog(Base):
    __tablename__ = "registros_acceso"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    user_id: Mapped[uuid.UUID | None] = mapped_column(
        "usuario_id", UUID(as_uuid=True), ForeignKey("usuarios.id"), nullable=True
    )
    event_type: Mapped[str] = mapped_column("tipo_evento", String(20), nullable=False)
    result: Mapped[str] = mapped_column("resultado", String(20), nullable=False)
    occurred_at: Mapped[datetime] = mapped_column(
        "fecha_hora", DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    user = relationship("User", back_populates="access_logs")
