from datetime import datetime
from typing import Literal

from pydantic import BaseModel, EmailStr, Field, field_validator

from app.schemas.parking_ops import SessionResponse

UserTypeLiteral = Literal["ADMINISTRADOR", "PERSONAL_AUTORIZADO", "VISITANTE"]


class VehiclePlateItem(BaseModel):
    id: int
    placa: str
    tipo_usuario: str
    activo: bool
    acceso_especial: bool


class UserListItem(BaseModel):
    id: str
    nombre: str
    correo: str | None
    telefono: str | None = None
    rol: str
    tipo_usuario: str = "VISITANTE"
    activo: bool
    acceso_especial: bool = False
    puede_editar: bool = True
    placas: list[VehiclePlateItem] = []


class UserCreateRequest(BaseModel):
    nombre: str = Field(min_length=2, max_length=100)
    correo: EmailStr | None = None
    telefono: str | None = Field(default=None, max_length=30)
    tipo_usuario: UserTypeLiteral = "VISITANTE"
    activo: bool = True
    password: str | None = Field(default=None, min_length=8, max_length=128)
    placas: list[str] = Field(default_factory=list)

    @field_validator("correo", mode="before")
    @classmethod
    def empty_email_to_none(cls, v):
        if isinstance(v, str) and not v.strip():
            return None
        return v

    @field_validator("telefono", "password", mode="before")
    @classmethod
    def empty_str_to_none(cls, v):
        if isinstance(v, str) and not v.strip():
            return None
        return v


class UserUpdateRequest(BaseModel):
    nombre: str | None = Field(default=None, min_length=2, max_length=100)
    correo: EmailStr | None = None
    telefono: str | None = Field(default=None, max_length=30)
    tipo_usuario: UserTypeLiteral | None = None
    activo: bool | None = None
    password: str | None = Field(default=None, min_length=8, max_length=128)

    @field_validator("correo", mode="before")
    @classmethod
    def empty_email_to_none(cls, v):
        if isinstance(v, str) and not v.strip():
            return None
        return v

    @field_validator("telefono", "password", mode="before")
    @classmethod
    def empty_str_to_none(cls, v):
        if isinstance(v, str) and not v.strip():
            return None
        return v


class PlateCreateRequest(BaseModel):
    placa: str = Field(min_length=3, max_length=20)


class PlateUpdateRequest(BaseModel):
    placa: str | None = Field(default=None, min_length=3, max_length=20)
    activo: bool | None = None


class UserResponse(UserListItem):
    created_at: datetime | None = None


class MyProfileUpdateRequest(BaseModel):
    nombre: str | None = Field(default=None, min_length=2, max_length=100)
    telefono: str | None = Field(default=None, max_length=30)
    password: str | None = Field(default=None, min_length=8, max_length=128)

    @field_validator("telefono", "password", mode="before")
    @classmethod
    def empty_str_to_none(cls, v):
        if isinstance(v, str) and not v.strip():
            return None
        return v


class MyActiveSessionItem(SessionResponse):
    tiempo_transcurrido_minutos: int
    monto_estimado_bs: float
    moneda: str


class MyAccountSummaryResponse(BaseModel):
    id: str
    nombre: str
    correo: str | None
    telefono: str | None = None
    rol: str
    tipo_usuario: str
    acceso_especial: bool
    puede_editar: bool
    tarifa_por_hora_bs: float
    moneda: str
    placas: list[VehiclePlateItem] = []
    sesiones_activas: list[MyActiveSessionItem] = []
    sesiones_recientes: list[SessionResponse] = []
