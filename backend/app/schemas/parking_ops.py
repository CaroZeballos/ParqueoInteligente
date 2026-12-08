from datetime import datetime

from pydantic import BaseModel, Field


class SystemConfigResponse(BaseModel):
    modo_operacion: str
    tarifa_por_hora_bs: float
    fraccion_cobro_minutos: int
    minutos_gracia: int
    moneda: str
    ir_entrada_detectado: bool
    ir_salida_detectado: bool
    ir_actualizado_en: datetime | None


class SystemConfigUpdate(BaseModel):
    modo_operacion: str | None = Field(default=None, pattern="^(REAL|DEMO)$")
    tarifa_por_hora_bs: float | None = Field(default=None, gt=0, le=1000)
    fraccion_cobro_minutos: int | None = Field(default=None, ge=1, le=60)
    minutos_gracia: int | None = Field(default=None, ge=0, le=60)


class SpecialAccessCreate(BaseModel):
    placa: str = Field(min_length=3, max_length=20)
    nombre_titular: str = Field(min_length=2, max_length=100)
    categoria: str = Field(default="permanente", pattern="^(administrador|personal|permanente)$")
    notas: str | None = Field(default=None, max_length=255)


class SpecialAccessResponse(BaseModel):
    id: int
    placa: str
    nombre_titular: str
    categoria: str
    activo: bool
    notas: str | None
    created_at: datetime


class CameraStatusUpdate(BaseModel):
    codigo: str = Field(pattern="^(ENTRADA|SALIDA)$")
    conectada: bool
    origen: str = Field(default="WEB_CAMARA", max_length=30)
    ultimo_error: str | None = Field(default=None, max_length=255)


class CameraStatusResponse(BaseModel):
    codigo: str
    conectada: bool
    origen: str
    ultima_placa: str | None
    ultimo_error: str | None
    ultima_lectura_en: datetime | None
    ultimo_latido_en: datetime | None


class QRScanRequest(BaseModel):
    qr_texto: str = Field(min_length=1, max_length=255)
    origen: str = Field(default="WEB_CAMARA", max_length=30)
    es_simulacion: bool = False


class SpaceAssignmentRequest(BaseModel):
    espacio_id: int = Field(gt=0)


class PaymentConfirmRequest(BaseModel):
    confirmado_por: str = Field(default="Administrador Parkeooo", min_length=2, max_length=150)


class BarrierCommandCreate(BaseModel):
    comando: str = Field(pattern="^(ABRIR_ENTRADA|CERRAR_ENTRADA|ABRIR_SALIDA|CERRAR_SALIDA)$")
    sesion_id: int | None = Field(default=None, gt=0)
    forzar_cierre: bool = False


class BarrierCommandConfirm(BaseModel):
    estado: str = Field(default="EJECUTADA", pattern="^(EJECUTADA|ERROR|CANCELADA|DEMO_SIMULADA)$")
    detalle: str | None = Field(default=None, max_length=255)


class BarrierCommandResponse(BaseModel):
    id: int
    puerta: str
    comando: str
    sesion_id: int | None
    estado: str
    modo_operacion: str
    detalle: str | None
    creado_en: datetime
    confirmado_en: datetime | None


class PaymentResponse(BaseModel):
    id: int
    sesion_id: int
    placa: str
    espacio_codigo: str | None
    tiempo_minutos: int
    tarifa_hora_bs: float
    monto_bs: float
    moneda: str
    estado: str
    modo_operacion: str
    hora_entrada: datetime | None = None
    confirmado_en: datetime | None
    confirmado_por: str | None
    created_at: datetime


class SessionResponse(BaseModel):
    id: int
    placa: str
    propietario_nombre: str | None = None
    espacio_id: int | None
    espacio_codigo: str | None
    tipo_usuario: str
    estado: str
    modo_operacion: str
    hora_entrada: datetime
    hora_solicitud_salida: datetime | None
    hora_salida: datetime | None
    tiempo_minutos: int | None
    requiere_confirmacion_espacio: bool
    asignacion_manual: bool
    pago: PaymentResponse | None = None


class QRProcessResponse(BaseModel):
    sesion: SessionResponse
    orden_barrera: BarrierCommandResponse | None = None
    mensaje: str


class EnabledSpaceSummary(BaseModel):
    id: int
    codigo: str
    estado_fisico: str
    estado_logico: str
    distancia_cm: float | None
    umbral_ocupado_cm: float | None
    lectura_vigente: bool
    ultima_lectura_en: datetime | None
    placa_asociada: str | None = None
    sesion_id: int | None = None
    hora_entrada: datetime | None = None
    tiempo_estacionado_minutos: int | None = None


class DeviceStatusSummary(BaseModel):
    identificador: str
    nombre: str
    activo: bool
    ultima_comunicacion_en: datetime | None
    en_linea: bool


class ExitEventCreate(BaseModel):
    timestamp: datetime | None = None
    clave_idempotencia: str = Field(min_length=8, max_length=100)
    ir_detectado: bool = True


class DemoSensorSimRequest(BaseModel):
    espacio_id: int = Field(ge=7, le=10)
    distancia_cm: float | None = Field(default=None, gt=0, le=400)
    lectura_valida: bool = True


class DemoIRSimRequest(BaseModel):
    puerta: str = Field(pattern="^(ENTRADA|SALIDA)$")
    detectado: bool


class HourlyOccupancyPoint(BaseModel):
    hora: str
    hora_num: int
    ingresos: int
    ocupados_max: int
    ocupacion_pct: int


class TodayHourlyOccupancyResponse(BaseModel):
    fecha: str
    zona_horaria: str
    capacidad_total: int
    hora_pico: HourlyOccupancyPoint | None = None
    puntos: list[HourlyOccupancyPoint]


class OperationsDashboardResponse(BaseModel):
    configuracion: SystemConfigResponse
    total_habilitados: int
    libres: int
    ocupados: int
    sin_lectura: int
    vehiculos_dentro: int
    ingresos_hoy_bs: float
    entradas_ir_hoy: int
    espacios_habilitados: list[EnabledSpaceSummary]
    espacios_fuera_servicio: list[str]
    sesiones_activas: list[SessionResponse]
    sesiones_recientes: list[SessionResponse]
    pagos_pendientes: list[PaymentResponse]
    pagos_historial: list[PaymentResponse]
    accesos_especiales: list[SpecialAccessResponse]
    camaras: list[CameraStatusResponse]
    ordenes_barrera: list[BarrierCommandResponse]
    dispositivos: list[DeviceStatusSummary]
