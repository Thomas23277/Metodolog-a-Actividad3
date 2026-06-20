import uuid
from datetime import datetime, timezone
from typing import Generic, Sequence, TypeVar

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.tenancy import get_current_tenant_id
from app.models.mixins import EntityMixin

T = TypeVar("T", bound=EntityMixin)


class BaseRepository(Generic[T]):
    def __init__(self, session: AsyncSession, model_class: type[T]):
        self._session = session
        self._model = model_class

    async def get(
        self, id: uuid.UUID, *, tenant_id: uuid.UUID | None = None
    ) -> T | None:
        tid = tenant_id or get_current_tenant_id()
        stmt = select(self._model).where(
            self._model.id == id,
            self._model.tenant_id == tid,
            self._model.deleted_at.is_(None),
        )
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def list(
        self, *, tenant_id: uuid.UUID | None = None
    ) -> Sequence[T]:
        tid = tenant_id or get_current_tenant_id()
        stmt = select(self._model).where(
            self._model.tenant_id == tid,
            self._model.deleted_at.is_(None),
        )
        result = await self._session.execute(stmt)
        return result.scalars().all()

    async def create(self, obj: T) -> T:
        self._session.add(obj)
        await self._session.flush()
        await self._session.refresh(obj)
        return obj

    async def update(self, obj: T) -> T:
        await self._session.flush()
        await self._session.refresh(obj)
        return obj

    async def delete(self, obj: T) -> None:
        obj.deleted_at = datetime.now(timezone.utc)
