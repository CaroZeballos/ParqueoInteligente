from datetime import datetime

from pydantic import BaseModel, Field


class EntryEventCreate(BaseModel):
    timestamp: datetime | None = None
    clave_idempotencia: str = Field(min_length=8, max_length=100)


class EntryEventResponse(BaseModel):
    id: int
    ocurrido_en: datetime
    recibido_en: datetime
    duplicado: bool


class StatisticsResponse(BaseModel):
    vehiculos_hoy: int
