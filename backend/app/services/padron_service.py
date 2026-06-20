import uuid
from typing import Sequence

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AppException, NotFoundException
from app.core.tenancy import get_current_tenant_id
from app.models.padron import EntradaPadron, VersionPadron
from app.repositories.padron_repository import (
    EntradaPadronRepository,
    VersionPadronRepository,
)
from app.schemas.padron import EntradaPadronInput, VersionPadronResponse


class PadronService:
    def __init__(self, db: AsyncSession):
        self._version_repo = VersionPadronRepository(db)
        self._entrada_repo = EntradaPadronRepository(db)
        self._session = db

    async def list_versiones(
        self, materia_id: uuid.UUID, cohorte_id: uuid.UUID
    ) -> list[VersionPadronResponse]:
        versiones = await self._version_repo.list(materia_id, cohorte_id)
        result: list[VersionPadronResponse] = []
        for v in versiones:
            total = await self._entrada_repo.count_by_version(v.id)
            result.append(VersionPadronResponse(
                id=v.id,
                materia_id=v.materia_id,
                cohorte_id=v.cohorte_id,
                cargado_por=v.cargado_por,
                cargado_at=v.cargado_at,
                activa=v.activa,
                total_entradas=total,
            ))
        return result

    async def get_version(self, id: uuid.UUID) -> VersionPadron:
        obj = await self._version_repo.get(id)
        if obj is None:
            raise NotFoundException("VersionPadron", str(id))
        return obj

    async def importar_padron(
        self,
        materia_id: uuid.UUID,
        cohorte_id: uuid.UUID,
        cargado_por: uuid.UUID,
        entradas: list[EntradaPadronInput],
    ) -> VersionPadron:
        """Create a new version with entries and activate it."""
        tenant_id = get_current_tenant_id()

        # Deactivate all previously active versions for this materia+cohorte
        await self._version_repo.deactivate_all(materia_id, cohorte_id)

        # Create new version
        version = VersionPadron(
            tenant_id=tenant_id,
            materia_id=materia_id,
            cohorte_id=cohorte_id,
            cargado_por=cargado_por,
            activa=True,
        )
        version = await self._version_repo.create(version)

        # Bulk create entries
        entrada_objs = [
            EntradaPadron(
                version_id=version.id,
                tenant_id=tenant_id,
                usuario_id=None,
                nombre=e.nombre,
                apellidos=e.apellidos,
                email=e.email,
                comision=e.comision,
                regional=e.regional,
            )
            for e in entradas
        ]
        await self._entrada_repo.bulk_create(entrada_objs)

        return version

    async def vaciar_materia(self, materia_id: uuid.UUID) -> int:
        """F1.5 — Delete all padron data for a materia."""
        count = await self._entrada_repo.delete_by_materia(materia_id)
        return count

    async def get_padron_activo(
        self, materia_id: uuid.UUID, cohorte_id: uuid.UUID
    ) -> VersionPadron | None:
        return await self._version_repo.get_activa(materia_id, cohorte_id)
