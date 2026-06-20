import uuid
from contextvars import ContextVar

from app.core.exceptions import TenantMismatchError

_current_tenant_id: ContextVar[uuid.UUID | None] = ContextVar(
    "current_tenant_id", default=None
)


def set_current_tenant_id(tenant_id: uuid.UUID | None) -> None:
    _current_tenant_id.set(tenant_id)


def get_current_tenant_id() -> uuid.UUID:
    tid = _current_tenant_id.get()
    if tid is None:
        raise TenantMismatchError()
    return tid

