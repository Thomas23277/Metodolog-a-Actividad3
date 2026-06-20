import uuid
from datetime import date
from typing import Sequence

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AppException, NotFoundException
from app.core.tenancy import get_current_tenant_id
from app.models.cohorte import Cohorte
from app.repositories.carrera_repository import CarreraRepository
from app.repositories.cohorte_repository import CohorteRepository


class CohorteService:
    def __init__(self, db: AsyncSession):
        self._repo = CohorteRepository(db)
        self._carrera_repo = CarreraRepository(db)

    async def list(self) -> Sequence[Cohorte]:
        return await self._repo.list()

    async def get(self, id: uuid.UUID) -> Cohorte:
        obj = await self._repo.get(id)
        if obj is None:
            raise NotFoundException("Cohorte", str(id))
        return obj

    async def create(
        self,
        carrera_id: uuid.UUID,
        nombre: str,
        anio: int,
        vig_desde: date,
        vig_hasta: date | None = None,
        estado: str = "activa",
    ) -> Cohorte:
        tenant_id = get_current_tenant_id()

        carrera = await self._carrera_repo.get(carrera_id, tenant_id=tenant_id)
        if carrera is None:
            raise NotFoundException("Carrera", str(carrera_id))
        if carrera.estado != "activa":
            raise AppException("La carrera debe estar activa para crear cohortes", status_code=400)

        if await self._repo.exists_by_carrera_y_nombre(carrera_id, nombre, tenant_id=tenant_id):
                    raise AppException("Ya existe una cohorte con ese nombre para esta carrera", status_code=400)

        obj = Cohorte(
            tenant_id=tenant_id,
            carrera_id=carrera_id,
            nombre=nombre,
            anio=anio,
            vig_desde=vig_desde,
            vig_hasta=vig_hasta,
            estado=estado,
        )
        return await self._repo.create(obj)

    async def update(
        self,
        id: uuid.UUID,
        carrera_id: uuid.UUID | None = None,
        nombre: str | None = None,
        anio: int | None = None,
        vig_desde: date | None = None,
        vig_hasta: date | None = None,
        estado: str | None = None,
    ) -> Cohorte:
        obj = await self.get(id)
        tenant_id = get_current_tenant_id()

        if carrera_id is not None:
            carrera = await self._carrera_repo.get(carrera_id, tenant_id=tenant_id)
            if carrera is None:
                raise NotFoundException("Carrera", str(carrera_id))
            if carrera.estado != "activa":
                raise AppException("La carrera debe estar activa", status_code=400)
            obj.carrera_id = carrera_id

        if nombre is not None:
            if nombre != obj.nombre or carrera_id is not None:
                cid = carrera_id if carrera_id is not None else obj.carrera_id
                if await self._repo.exists_by_carrera_y_nombre(cid, nombre, tenant_id=tenant_id):
                    raise AppException("Ya existe una cohorte con ese nombre para esta carrera", status_code=400)
            obj.nombre = nombre
        if anio is not None:
            obj.anio = anio
        if vig_desde is not None:
            obj.vig_desde = vig_desde
        if vig_hasta is not None:
            obj.vig_hasta = vig_hasta
        if estado is not None:
            obj.estado = estado
        return await self._repo.update(obj)

    async def delete(self, id: uuid.UUID) -> None:
        obj = await self.get(id)
        await self._repo.delete(obj)
