import uuid
from typing import Sequence

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AppException, NotFoundException
from app.core.tenancy import get_current_tenant_id
from app.models.carrera import Carrera
from app.repositories.carrera_repository import CarreraRepository


class CarreraService:
    def __init__(self, db: AsyncSession):
        self._repo = CarreraRepository(db)

    async def list(self) -> Sequence[Carrera]:
        return await self._repo.list()

    async def get(self, id: uuid.UUID) -> Carrera:
        obj = await self._repo.get(id)
        if obj is None:
            raise NotFoundException("Carrera", str(id))
        return obj

    async def create(self, codigo: str, nombre: str, estado: str = "activa") -> Carrera:
        tenant_id = get_current_tenant_id()
        if await self._repo.exists_by_codigo(codigo, tenant_id=tenant_id):
            raise AppException("El código ya existe", status_code=400)
        obj = Carrera(
            tenant_id=tenant_id,
            codigo=codigo,
            nombre=nombre,
            estado=estado,
        )
        return await self._repo.create(obj)

    async def update(
        self, id: uuid.UUID, codigo: str | None = None, nombre: str | None = None, estado: str | None = None
    ) -> Carrera:
        obj = await self.get(id)
        if codigo is not None:
            if codigo != obj.codigo:
                tenant_id = get_current_tenant_id()
                if await self._repo.exists_by_codigo(codigo, tenant_id=tenant_id):
                    raise AppException("El código ya existe", status_code=400)
            obj.codigo = codigo
        if nombre is not None:
            obj.nombre = nombre
        if estado is not None:
            obj.estado = estado
        return await self._repo.update(obj)

    async def delete(self, id: uuid.UUID) -> None:
        obj = await self.get(id)
        await self._repo.delete(obj)
