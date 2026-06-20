import uuid

from sqlalchemy import select

from app.core.tenancy import get_current_tenant_id
from app.models.cohorte import Cohorte
from app.repositories.base import BaseRepository


class CohorteRepository(BaseRepository[Cohorte]):
    def __init__(self, session):
        super().__init__(session, Cohorte)

    async def exists_by_carrera_y_nombre(
        self, carrera_id: uuid.UUID, nombre: str, *, tenant_id: uuid.UUID | None = None
    ) -> bool:
        tid = tenant_id or get_current_tenant_id()
        stmt = select(self._model).where(
            self._model.carrera_id == carrera_id,
            self._model.nombre == nombre,
            self._model.tenant_id == tid,
            self._model.deleted_at.is_(None),
        )
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none() is not None
