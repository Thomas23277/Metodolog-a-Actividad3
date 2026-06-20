import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class VersionPadronResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True, extra="forbid")

    id: uuid.UUID
    materia_id: uuid.UUID
    cohorte_id: uuid.UUID
    cargado_por: uuid.UUID
    cargado_at: datetime
    activa: bool
    total_entradas: int = 0


class VersionPadronDetail(BaseModel):
    model_config = ConfigDict(from_attributes=True, extra="forbid")

    id: uuid.UUID
    materia_id: uuid.UUID
    cohorte_id: uuid.UUID
    cargado_por: uuid.UUID
    cargado_at: datetime
    activa: bool
    entradas: list["EntradaPadronResponse"] = []


class EntradaPadronResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True, extra="forbid")

    id: uuid.UUID
    usuario_id: uuid.UUID | None
    nombre: str
    apellidos: str
    email: str
    comision: str | None
    regional: str | None


class EntradaPadronInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    nombre: str = Field(..., min_length=1, max_length=255)
    apellidos: str = Field(..., min_length=1, max_length=255)
    email: str = Field(..., max_length=255)
    comision: str | None = Field(None, max_length=100)
    regional: str | None = Field(None, max_length=100)


class ImportPadronResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    version_id: uuid.UUID
    total_importados: int
    message: str
