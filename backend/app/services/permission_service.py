import uuid
from datetime import date

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.tenancy import get_current_tenant_id
from app.models.role import Permiso, Rol, RolPermiso
from app.models.asignacion import Asignacion


class PermissionService:
    def __init__(self, db: AsyncSession):
        self._db = db

    async def get_permissions_by_role(self, rol_id: uuid.UUID) -> set[str]:
        stmt = (
            select(Permiso.codigo)
            .join(RolPermiso, RolPermiso.permiso_id == Permiso.id)
            .where(RolPermiso.rol_id == rol_id)
        )
        result = await self._db.execute(stmt)
        return set(result.scalars().all())

    async def get_user_permissions(self, usuario_id: uuid.UUID) -> set[str]:
        today = date.today()
        tenant_id = get_current_tenant_id()

        asignaciones_stmt = select(Asignacion.rol).where(
            Asignacion.usuario_id == usuario_id,
            Asignacion.tenant_id == tenant_id,
            Asignacion.deleted_at.is_(None),
            Asignacion.desde <= today,
            (Asignacion.hasta.is_(None) | (Asignacion.hasta >= today)),
        )
        result = await self._db.execute(asignaciones_stmt)
        role_codes = set(result.scalars().all())

        if not role_codes:
            return set()

        roles_stmt = select(Rol.id).where(
            Rol.codigo.in_(role_codes),
            Rol.tenant_id == tenant_id,
        )
        result = await self._db.execute(roles_stmt)
        role_ids = [row[0] for row in result.all()]

        if not role_ids:
            return set()

        permiso_stmt = (
            select(Permiso.codigo)
            .join(RolPermiso, RolPermiso.permiso_id == Permiso.id)
            .where(RolPermiso.rol_id.in_(role_ids))
        )
        result = await self._db.execute(permiso_stmt)
        return set(result.scalars().all())

    async def user_has_permission(
        self, usuario_id: uuid.UUID, codigo: str
    ) -> bool:
        permissions = await self.get_user_permissions(usuario_id)
        return codigo in permissions

    async def assign_permission_to_role(
        self, rol_id: uuid.UUID, permiso_id: uuid.UUID
    ) -> None:
        rp = RolPermiso(rol_id=rol_id, permiso_id=permiso_id)
        self._db.add(rp)
        await self._db.flush()

    async def remove_permission_from_role(
        self, rol_id: uuid.UUID, permiso_id: uuid.UUID
    ) -> None:
        stmt = select(RolPermiso).where(
            RolPermiso.rol_id == rol_id,
            RolPermiso.permiso_id == permiso_id,
        )
        result = await self._db.execute(stmt)
        rp = result.scalar_one_or_none()
        if rp is not None:
            await self._db.delete(rp)
            await self._db.flush()
