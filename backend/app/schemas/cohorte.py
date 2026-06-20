import uuid
from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field


class CohorteBase(BaseModel):
    model_config = ConfigDict(extra="forbid")

    carrera_id: uuid.UUID
    nombre: str = Field(..., min_length=1, max_length=255)
    anio: int = Field(..., ge=1900, le=2150)
    vig_desde: date
    vig_hasta: date | None = None
    estado: str = Field(default="activa", pattern=r"^(activa|inactiva)$")


class CohorteCreate(CohorteBase):
    pass


class CohorteUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    carrera_id: uuid.UUID | None = None
    nombre: str | None = Field(None, min_length=1, max_length=255)
    anio: int | None = Field(None, ge=1900, le=2150)
    vig_desde: date | None = None
    vig_hasta: date | None = None
    estado: str | None = Field(None, pattern=r"^(activa|inactiva)$")


class CohorteResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True, extra="forbid")

    id: uuid.UUID
    tenant_id: uuid.UUID
    carrera_id: uuid.UUID
    nombre: str
    anio: int
    vig_desde: date
    vig_hasta: date | None
    estado: str
    created_at: datetime
    updated_at: datetime
