import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class CarreraBase(BaseModel):
    model_config = ConfigDict(extra="forbid")

    codigo: str = Field(..., min_length=1, max_length=50)
    nombre: str = Field(..., min_length=1, max_length=255)
    estado: str = Field(default="activa", pattern=r"^(activa|inactiva)$")


class CarreraCreate(CarreraBase):
    pass


class CarreraUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    codigo: str | None = Field(None, min_length=1, max_length=50)
    nombre: str | None = Field(None, min_length=1, max_length=255)
    estado: str | None = Field(None, pattern=r"^(activa|inactiva)$")


class CarreraResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True, extra="forbid")

    id: uuid.UUID
    tenant_id: uuid.UUID
    codigo: str
    nombre: str
    estado: str
    created_at: datetime
    updated_at: datetime
