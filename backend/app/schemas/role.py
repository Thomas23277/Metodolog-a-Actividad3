import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class RolBase(BaseModel):
    model_config = ConfigDict(extra="forbid")

    codigo: str = Field(..., min_length=1, max_length=50)
    nombre: str = Field(..., min_length=1, max_length=255)
    descripcion: str | None = None


class RolCreate(RolBase):
    pass


class RolRead(RolBase):
    model_config = ConfigDict(from_attributes=True, extra="forbid")

    id: uuid.UUID
    tenant_id: uuid.UUID


class PermisoBase(BaseModel):
    model_config = ConfigDict(extra="forbid")

    codigo: str = Field(..., min_length=1, max_length=100)
    modulo: str = Field(..., min_length=1, max_length=50)
    accion: str = Field(..., min_length=1, max_length=50)
    nombre: str = Field(..., min_length=1, max_length=255)
    scope_propio: bool = False


class PermisoCreate(PermisoBase):
    pass


class PermisoRead(PermisoBase):
    model_config = ConfigDict(from_attributes=True, extra="forbid")

    id: uuid.UUID


class RolPermisoCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    rol_id: uuid.UUID
    permiso_id: uuid.UUID


class RolPermisoRead(BaseModel):
    model_config = ConfigDict(from_attributes=True, extra="forbid")

    id: uuid.UUID
    rol_id: uuid.UUID
    permiso_id: uuid.UUID
