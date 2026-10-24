from datetime import datetime

from pydantic import BaseModel, Field, model_validator

from app.models.space import PhysicalState


class ReadingCreate(BaseModel):
    id_espacio: int = Field(gt=0)
    valor_distancia_cm: float | None = None
    lectura_valida: bool
    timestamp: datetime
    clave_idempotencia: str = Field(min_length=8, max_length=100)

    @model_validator(mode="after")
    def validate_distance_consistency(self):
        if self.lectura_valida and self.valor_distancia_cm is None:
            raise ValueError("Una lectura válida debe incluir valor_distancia_cm")
        if not self.lectura_valida and self.valor_distancia_cm is not None:
            raise ValueError("Una lectura inválida debe enviar valor_distancia_cm=null")
        return self


class ReadingResponse(BaseModel):
    id: int
    id_espacio: int
    estado_fisico: PhysicalState
    valor_distancia_cm: float | None
    lectura_valida: bool
    medida_en: datetime
    recibida_en: datetime
    duplicada: bool
