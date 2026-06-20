import uuid

from sqlalchemy import select

from app.core.tenancy import get_current_tenant_id
from app.models.carrera import Carrera
from app.repositories.base import BaseRepository


class CarreraRepository(BaseRepository[Carrera]):
    def __init__(self, session):
        super().__init__(session, Carrera)

    async def exists_by_codigo(self, codigo: str, *, tenant_id: uuid.UUID | None = None) -> bool:
        tid = tenant_id or get_current_tenant_id()
        stmt = select(self._model).where(
            self._model.codigo == codigo,
            self._model.tenant_id == tid,
            self._model.deleted_at.is_(None),
        )
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none() is not None
