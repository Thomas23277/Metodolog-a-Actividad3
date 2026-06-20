import uuid
from collections.abc import AsyncGenerator

from fastapi import Depends, Request
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.core.database import create_session_factory
from app.core.exceptions import UnauthorizedError
from app.core.security import decode_token
from app.core.tenancy import set_current_tenant_id
from app.models.usuario import Usuario

_session_factory = None
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login", auto_error=False)


def set_session_factory(factory):
    global _session_factory
    _session_factory = factory


async def get_db() -> AsyncGenerator[AsyncSession | None, None]:
    if _session_factory is None:
        yield None
        return
    async with _session_factory() as session:
        try:
            yield session
        finally:
            await session.close()


async def resolve_tenant_id(
    request: Request,
    token: str = Depends(oauth2_scheme),
) -> uuid.UUID:
    # 1. Try explicit header first (for service-to-service calls)
    tenant_str = request.headers.get("X-Tenant-ID")
    if tenant_str:
        try:
            tenant_id = uuid.UUID(tenant_str)
            set_current_tenant_id(tenant_id)
            return tenant_id
        except ValueError:
            raise UnauthorizedError("Invalid X-Tenant-ID format")

    # 2. Fallback to tenant_id from JWT claims
    if not token:
        raise UnauthorizedError("X-Tenant-ID header required")
    settings = Settings()
    payload = decode_token(token, settings.SECRET_KEY)
    tid = payload.get("tenant_id")
    if not tid:
        raise UnauthorizedError("No tenant in token")
    try:
        tenant_id = uuid.UUID(tid)
    except ValueError:
        raise UnauthorizedError("Invalid tenant in token")
    set_current_tenant_id(tenant_id)
    return tenant_id


async def get_current_user(
    db: AsyncSession = Depends(get_db),
    token: str = Depends(oauth2_scheme),
) -> Usuario:
    if not token:
        raise UnauthorizedError("Not authenticated")

    settings = Settings()
    payload = decode_token(token, settings.SECRET_KEY)
    if payload.get("type") != "access":
        raise UnauthorizedError("Invalid token type")

    user_id = payload.get("sub")
    if user_id is None:
        raise UnauthorizedError("Invalid token claims")

    stmt = select(Usuario).where(
        Usuario.id == uuid.UUID(user_id), Usuario.deleted_at.is_(None)
    )
    result = await db.execute(stmt)
    user = result.scalar_one_or_none()
    if user is None:
        raise UnauthorizedError("User not found")

    set_current_tenant_id(user.tenant_id)
    return user
