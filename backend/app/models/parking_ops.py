import uuid
from datetime import datetime
from enum import StrEnum

from sqlalchemy import (
    BigInteger,
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin

AutoIntPK = BigInteger().with_variant(Integer, "sqlite")


class OperationMode(StrEnum):
    REAL = "REAL"
    DEMO = "DEMO"


class VehicleUserType(StrEnum):
    VISITOR = "visitante"
    SPECIAL = "especial"


class SessionStatus(StrEnum):
    SEARCHING = "BUSCANDO_ESTACIONAMIENTO"
    PARKED = "ESTACIONADO"
    WAITING_SPACE_CONFIRMATION = "ESPERANDO_CONFIRMACION_ESPACIO"
    WAITING_PAYMENT = "ESPERANDO_PAGO"
    EXIT_AUTHORIZED = "SALIDA_AUTORIZADA"
    FINISHED = "FINALIZADA"
    CANCELLED = "CANCELADA"


class PaymentStatus(StrEnum):
    PENDING = "PENDIENTE"
    PAID = "PAGADO"
    EXEMPT = "EXENTO"


class BarrierGate(StrEnum):
    ENTRY = "ENTRADA"
    EXIT = "SALIDA"


class BarrierCommandName(StrEnum):
    OPEN_ENTRY = "ABRIR_ENTRADA"
    CLOSE_ENTRY = "CERRAR_ENTRADA"
    OPEN_EXIT = "ABRIR_SALIDA"
    CLOSE_EXIT = "CERRAR_SALIDA"


class BarrierCommandStatus(StrEnum):
    PENDING = "PENDIENTE"
    EXECUTED = "EJECUTADA"
    ERROR = "ERROR"
    DEMO_SIMULATED = "DEMO_SIMULADA"


class Vehicle(TimestampMixin, Base):
    __tablename__ = "vehiculos"

    id: Mapped[int] = mapped_column(AutoIntPK, primary_key=True, autoincrement=True)
    plate: Mapped[str] = mapped_column("placa", String(20), unique=True, nullable=False, index=True)
    user_type: Mapped[str] = mapped_column(
        "tipo_usuario", String(20), default=VehicleUserType.VISITOR.value, nullable=False
    )
    user_id: Mapped[uuid.UUID | None] = mapped_column(
        "usuario_id", UUID(as_uuid=True), ForeignKey("usuarios.id", ondelete="SET NULL"), nullable=True, index=True
    )
    active: Mapped[bool] = mapped_column("activo", Boolean, default=True, nullable=False)

    user = relationship("User", back_populates="vehicles")
    sessions = relationship("ParkingSession", back_populates="vehicle")


class SpecialAccess(TimestampMixin, Base):
    __tablename__ = "accesos_especiales"

    id: Mapped[int] = mapped_column(AutoIntPK, primary_key=True, autoincrement=True)
    plate: Mapped[str] = mapped_column("placa", String(20), unique=True, nullable=False, index=True)
    holder_name: Mapped[str] = mapped_column("nombre_titular", String(100), nullable=False)
    category: Mapped[str] = mapped_column("categoria", String(40), default="permanente", nullable=False)
    active: Mapped[bool] = mapped_column("activo", Boolean, default=True, nullable=False)
    notes: Mapped[str | None] = mapped_column("notas", String(255))
    user_id: Mapped[uuid.UUID | None] = mapped_column(
        "usuario_id", UUID(as_uuid=True), ForeignKey("usuarios.id", ondelete="SET NULL"), nullable=True, index=True
    )

    user = relationship("User")


class ParkingSession(TimestampMixin, Base):
    __tablename__ = "sesiones_estacionamiento"
    __table_args__ = (
        Index(
            "uq_sesion_activa_placa",
            "placa",
            unique=True,
            sqlite_where=text("estado NOT IN ('FINALIZADA', 'CANCELADA')"),
            postgresql_where=text("estado NOT IN ('FINALIZADA', 'CANCELADA')"),
        ),
    )

    id: Mapped[int] = mapped_column(AutoIntPK, primary_key=True, autoincrement=True)
    vehicle_id: Mapped[int] = mapped_column(
        "vehiculo_id", ForeignKey("vehiculos.id", ondelete="RESTRICT"), nullable=False
    )
    plate: Mapped[str] = mapped_column("placa", String(20), nullable=False, index=True)
    space_id: Mapped[int | None] = mapped_column(
        "espacio_id", ForeignKey("espacios.id", ondelete="RESTRICT"), nullable=True
    )
    user_type: Mapped[str] = mapped_column("tipo_usuario", String(20), nullable=False)
    status: Mapped[str] = mapped_column("estado", String(40), nullable=False, index=True)
    operation_mode: Mapped[str] = mapped_column(
        "modo_operacion", String(15), default=OperationMode.REAL.value, nullable=False
    )
    entry_at: Mapped[datetime] = mapped_column(
        "hora_entrada", DateTime(timezone=True), nullable=False
    )
    exit_requested_at: Mapped[datetime | None] = mapped_column(
        "hora_solicitud_salida", DateTime(timezone=True)
    )
    exit_at: Mapped[datetime | None] = mapped_column("hora_salida", DateTime(timezone=True))
    duration_minutes: Mapped[int | None] = mapped_column("tiempo_minutos", Integer)
    requires_space_confirmation: Mapped[bool] = mapped_column(
        "requiere_confirmacion_espacio", Boolean, default=False, nullable=False
    )
    manual_assignment: Mapped[bool] = mapped_column(
        "asignacion_manual", Boolean, default=False, nullable=False
    )
    entry_qr_raw: Mapped[str | None] = mapped_column("qr_entrada_raw", String(255))
    exit_qr_raw: Mapped[str | None] = mapped_column("qr_salida_raw", String(255))

    vehicle = relationship("Vehicle", back_populates="sessions")
    space = relationship("Space")
    payment = relationship("Payment", back_populates="session", uselist=False)


class Payment(TimestampMixin, Base):
    __tablename__ = "pagos"

    id: Mapped[int] = mapped_column(AutoIntPK, primary_key=True, autoincrement=True)
    session_id: Mapped[int] = mapped_column(
        "sesion_id", ForeignKey("sesiones_estacionamiento.id", ondelete="RESTRICT"), unique=True, nullable=False
    )
    plate: Mapped[str] = mapped_column("placa", String(20), nullable=False, index=True)
    space_code: Mapped[str | None] = mapped_column("espacio_codigo", String(10))
    duration_minutes: Mapped[int] = mapped_column("tiempo_minutos", Integer, nullable=False)
    hourly_rate_bs: Mapped[float] = mapped_column("tarifa_hora_bs", Float, nullable=False)
    amount_bs: Mapped[float] = mapped_column("monto_bs", Float, nullable=False)
    currency: Mapped[str] = mapped_column("moneda", String(10), default="Bs", nullable=False)
    status: Mapped[str] = mapped_column(
        "estado", String(20), default=PaymentStatus.PENDING.value, nullable=False, index=True
    )
    operation_mode: Mapped[str] = mapped_column(
        "modo_operacion", String(15), default=OperationMode.REAL.value, nullable=False
    )
    confirmed_at: Mapped[datetime | None] = mapped_column("confirmado_en", DateTime(timezone=True))
    confirmed_by: Mapped[str | None] = mapped_column("confirmado_por", String(150))

    session = relationship("ParkingSession", back_populates="payment")


class ExitEvent(Base):
    __tablename__ = "eventos_salida"
    __table_args__ = (
        UniqueConstraint(
            "dispositivo_id",
            "clave_idempotencia",
            name="uq_evento_salida_dispositivo_idempotencia",
        ),
    )

    id: Mapped[int] = mapped_column(AutoIntPK, primary_key=True, autoincrement=True)
    device_id: Mapped[uuid.UUID | None] = mapped_column(
        "dispositivo_id",
        UUID(as_uuid=True),
        ForeignKey("dispositivos.id", ondelete="RESTRICT"),
        nullable=True,
    )
    session_id: Mapped[int | None] = mapped_column(
        "sesion_id", ForeignKey("sesiones_estacionamiento.id", ondelete="SET NULL"), nullable=True
    )
    plate: Mapped[str | None] = mapped_column("placa", String(20))
    result: Mapped[str] = mapped_column("resultado", String(40), default="detectado", nullable=False)
    operation_mode: Mapped[str] = mapped_column(
        "modo_operacion", String(15), default=OperationMode.REAL.value, nullable=False
    )
    occurred_at: Mapped[datetime] = mapped_column(
        "ocurrido_en", DateTime(timezone=True), index=True, nullable=False
    )
    received_at: Mapped[datetime] = mapped_column(
        "recibido_en", DateTime(timezone=True), nullable=False
    )
    idempotency_key: Mapped[str | None] = mapped_column("clave_idempotencia", String(100))


class BarrierCommand(Base):
    __tablename__ = "ordenes_barrera"

    id: Mapped[int] = mapped_column(AutoIntPK, primary_key=True, autoincrement=True)
    gate: Mapped[str] = mapped_column("puerta", String(20), nullable=False, index=True)
    command: Mapped[str] = mapped_column("comando", String(30), nullable=False)
    session_id: Mapped[int | None] = mapped_column(
        "sesion_id", ForeignKey("sesiones_estacionamiento.id", ondelete="SET NULL"), nullable=True
    )
    status: Mapped[str] = mapped_column(
        "estado", String(20), default=BarrierCommandStatus.PENDING.value, nullable=False, index=True
    )
    operation_mode: Mapped[str] = mapped_column(
        "modo_operacion", String(15), default=OperationMode.REAL.value, nullable=False
    )
    detail: Mapped[str | None] = mapped_column("detalle", String(255))
    created_at: Mapped[datetime] = mapped_column(
        "creado_en", DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    confirmed_at: Mapped[datetime | None] = mapped_column("confirmado_en", DateTime(timezone=True))


class CameraState(Base):
    __tablename__ = "estado_camaras"

    code: Mapped[str] = mapped_column("codigo", String(20), primary_key=True)
    connected: Mapped[bool] = mapped_column("conectada", Boolean, default=False, nullable=False)
    source: Mapped[str] = mapped_column("origen", String(30), default="DESCONECTADA", nullable=False)
    last_plate: Mapped[str | None] = mapped_column("ultima_placa", String(20))
    last_error: Mapped[str | None] = mapped_column("ultimo_error", String(255))
    last_read_at: Mapped[datetime | None] = mapped_column("ultima_lectura_en", DateTime(timezone=True))
    last_heartbeat_at: Mapped[datetime | None] = mapped_column("ultimo_latido_en", DateTime(timezone=True))


class SystemConfig(Base):
    __tablename__ = "configuracion_sistema"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    operation_mode: Mapped[str] = mapped_column(
        "modo_operacion", String(15), default=OperationMode.REAL.value, nullable=False
    )
    hourly_rate_bs: Mapped[float] = mapped_column("tarifa_por_hora_bs", Float, default=5.0, nullable=False)
    billing_fraction_minutes: Mapped[int] = mapped_column(
        "fraccion_cobro_minutos", Integer, default=30, nullable=False
    )
    grace_minutes: Mapped[int] = mapped_column("minutos_gracia", Integer, default=0, nullable=False)
    currency: Mapped[str] = mapped_column("moneda", String(10), default="Bs", nullable=False)
    entry_ir_detected: Mapped[bool] = mapped_column("ir_entrada_detectado", Boolean, default=False, nullable=False)
    exit_ir_detected: Mapped[bool] = mapped_column("ir_salida_detectado", Boolean, default=False, nullable=False)
    ir_updated_at: Mapped[datetime | None] = mapped_column("ir_actualizado_en", DateTime(timezone=True))
    updated_at: Mapped[datetime] = mapped_column(
        "updated_at", DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )
