import uuid
from datetime import date
from typing import Sequence

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AppException, NotFoundException
from app.core.tenancy import get_current_tenant_id
from app.models.asignacion import Asignacion
from app.repositories.base import BaseRepository
from app.services.carrera_service import CarreraService


class AsignacionService:
    def __init__(self, db: AsyncSession):
        self._repo = BaseRepository(db, Asignacion)
        self._db = db

    async def list(self) -> Sequence[Asignacion]:
        return await self._repo.list()

    async def get(self, id: uuid.UUID) -> Asignacion:
        obj = await self._repo.get(id)
        if obj is None:
            raise NotFoundException("Asignacion", str(id))
        return obj

    async def create(self, **kwargs: object) -> Asignacion:
        tenant_id = get_current_tenant_id()
        await self._validate_fk(tenant_id, kwargs)

        obj = Asignacion(tenant_id=tenant_id, **kwargs)
        return await self._repo.create(obj)

    async def update(self, id: uuid.UUID, **kwargs: object) -> Asignacion:
        obj = await self.get(id)
        fk_args = {
            k: v for k, v in kwargs.items()
            if k in ("usuario_id", "materia_id", "carrera_id", "cohorte_id", "responsable_id")
            and v is not None
        }
        if fk_args:
            await self._validate_fk(obj.tenant_id, fk_args)

        for key, value in kwargs.items():
            setattr(obj, key, value)
        return await self._repo.update(obj)

    async def delete(self, id: uuid.UUID) -> None:
        obj = await self.get(id)
        await self._repo.delete(obj)

    async def is_active(self, id: uuid.UUID) -> bool:
        obj = await self.get(id)
        today = date.today()
        if obj.hasta is not None and obj.hasta < today:
            return False
        return True

    async def _validate_fk(self, tenant_id: uuid.UUID, kwargs: dict) -> None:
        from app.models.usuario import Usuario
        from app.models.materia import Materia
        from app.models.cohorte import Cohorte
        from sqlalchemy import select

        if "usuario_id" in kwargs and kwargs["usuario_id"] is not None:
            stmt = select(Usuario).where(
                Usuario.id == kwargs["usuario_id"],
                Usuario.tenant_id == tenant_id,
                Usuario.deleted_at.is_(None),
            )
            result = await self._db.execute(stmt)
            if result.scalar_one_or_none() is None:
                raise NotFoundException("Usuario", str(kwargs["usuario_id"]))

        if "materia_id" in kwargs and kwargs["materia_id"] is not None:
            stmt = select(Materia).where(
                Materia.id == kwargs["materia_id"],
                Materia.tenant_id == tenant_id,
                Materia.deleted_at.is_(None),
            )
            result = await self._db.execute(stmt)
            if result.scalar_one_or_none() is None:
                raise NotFoundException("Materia", str(kwargs["materia_id"]))

        if "carrera_id" in kwargs and kwargs["carrera_id"] is not None:
            carrera_svc = CarreraService(self._db)
            try:
                carrera = await carrera_svc.get(kwargs["carrera_id"])
                if carrera.estado != "activa":
                    raise AppException("La carrera no está activa", status_code=400)
            except NotFoundException:
                raise NotFoundException("Carrera", str(kwargs["carrera_id"]))

        if "cohorte_id" in kwargs and kwargs["cohorte_id"] is not None:
            stmt = select(Cohorte).where(
                Cohorte.id == kwargs["cohorte_id"],
                Cohorte.tenant_id == tenant_id,
                Cohorte.deleted_at.is_(None),
            )
            result = await self._db.execute(stmt)
            if result.scalar_one_or_none() is None:
                raise NotFoundException("Cohorte", str(kwargs["cohorte_id"]))

        if "responsable_id" in kwargs and kwargs["responsable_id"] is not None:
            stmt = select(Usuario).where(
                Usuario.id == kwargs["responsable_id"],
                Usuario.tenant_id == tenant_id,
                Usuario.deleted_at.is_(None),
            )
            result = await self._db.execute(stmt)
            if result.scalar_one_or_none() is None:
                raise NotFoundException("Usuario", str(kwargs["responsable_id"]))

    async def get_active_by_usuario(self, usuario_id: uuid.UUID) -> list[Asignacion]:
        today = date.today()
        tenant_id = get_current_tenant_id()
        from sqlalchemy import select

        stmt = select(Asignacion).where(
            Asignacion.usuario_id == usuario_id,
            Asignacion.tenant_id == tenant_id,
            Asignacion.deleted_at.is_(None),
            Asignacion.desde <= today,
            (Asignacion.hasta.is_(None) | (Asignacion.hasta >= today)),
        )
        result = await self._db.execute(stmt)
        return list(result.scalars().all())
