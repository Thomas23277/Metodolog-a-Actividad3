import uuid
from typing import Sequence

from sqlalchemy import select, func, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.tenancy import get_current_tenant_id
from app.models.padron import EntradaPadron, VersionPadron


class VersionPadronRepository:
    def __init__(self, session: AsyncSession):
        self._session = session

    async def get(self, id: uuid.UUID) -> VersionPadron | None:
        tid = get_current_tenant_id()
        stmt = (
            select(VersionPadron)
            .where(
                VersionPadron.id == id,
                VersionPadron.tenant_id == tid,
                VersionPadron.deleted_at.is_(None),
            )
            .options(selectinload(VersionPadron.entradas))
        )
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def list(self, materia_id: uuid.UUID, cohorte_id: uuid.UUID) -> Sequence[VersionPadron]:
        tid = get_current_tenant_id()
        stmt = (
            select(VersionPadron)
            .where(
                VersionPadron.tenant_id == tid,
                VersionPadron.materia_id == materia_id,
                VersionPadron.cohorte_id == cohorte_id,
                VersionPadron.deleted_at.is_(None),
            )
            .order_by(VersionPadron.cargado_at.desc())
        )
        result = await self._session.execute(stmt)
        return result.scalars().all()

    async def get_activa(self, materia_id: uuid.UUID, cohorte_id: uuid.UUID) -> VersionPadron | None:
        tid = get_current_tenant_id()
        stmt = (
            select(VersionPadron)
            .where(
                VersionPadron.tenant_id == tid,
                VersionPadron.materia_id == materia_id,
                VersionPadron.cohorte_id == cohorte_id,
                VersionPadron.activa.is_(True),
                VersionPadron.deleted_at.is_(None),
            )
            .options(selectinload(VersionPadron.entradas))
        )
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def deactivate_all(self, materia_id: uuid.UUID, cohorte_id: uuid.UUID) -> None:
        tid = get_current_tenant_id()
        stmt = (
            update(VersionPadron)
            .where(
                VersionPadron.tenant_id == tid,
                VersionPadron.materia_id == materia_id,
                VersionPadron.cohorte_id == cohorte_id,
                VersionPadron.activa.is_(True),
            )
            .values(activa=False)
        )
        await self._session.execute(stmt)

    async def create(self, obj: VersionPadron) -> VersionPadron:
        self._session.add(obj)
        await self._session.flush()
        await self._session.refresh(obj)
        return obj

    async def update(self, obj: VersionPadron) -> VersionPadron:
        await self._session.flush()
        await self._session.refresh(obj)
        return obj

    async def delete(self, obj: VersionPadron) -> None:
        from datetime import datetime, timezone
        obj.deleted_at = datetime.now(timezone.utc)


class EntradaPadronRepository:
    def __init__(self, session: AsyncSession):
        self._session = session

    async def bulk_create(self, entradas: list[EntradaPadron]) -> list[EntradaPadron]:
        self._session.add_all(entradas)
        await self._session.flush()
        return entradas

    async def count_by_version(self, version_id: uuid.UUID) -> int:
        stmt = select(func.count(EntradaPadron.id)).where(
            EntradaPadron.version_id == version_id
        )
        result = await self._session.execute(stmt)
        return result.scalar_one()

    async def delete_by_materia(self, materia_id: uuid.UUID) -> int:
        """Delete all versions + entries for a materia (soft delete versions)."""
        tid = get_current_tenant_id()
        # Get all version IDs for this materia
        stmt = select(VersionPadron.id).where(
            VersionPadron.tenant_id == tid,
            VersionPadron.materia_id == materia_id,
            VersionPadron.deleted_at.is_(None),
        )
        result = await self._session.execute(stmt)
        version_ids = list(result.scalars().all())

        if not version_ids:
            return 0

        # Entries cascade delete, just soft-delete versions
        from datetime import datetime, timezone
        now = datetime.now(timezone.utc)
        stmt_del = (
            update(VersionPadron)
            .where(VersionPadron.id.in_(version_ids))
            .values(deleted_at=now)
        )
        await self._session.execute(stmt_del)
        return len(version_ids)
