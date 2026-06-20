from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_current_user, get_db
from app.core.exceptions import ForbiddenError
from app.models.usuario import Usuario
from app.services.permission_service import PermissionService


class RequirePermission:
    def __init__(self, codigo: str):
        self._codigo = codigo

    async def __call__(
        self,
        user: Usuario = Depends(get_current_user),
        db: AsyncSession = Depends(get_db),
    ) -> None:
        svc = PermissionService(db)
        has_perm = await svc.user_has_permission(user.id, self._codigo)
        if not has_perm:
            raise ForbiddenError(
                f"Missing required permission: {self._codigo}"
            )


def require_permission(codigo: str):
    return Depends(RequirePermission(codigo))
