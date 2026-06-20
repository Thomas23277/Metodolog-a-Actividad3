from datetime import date
import uuid

import pytest

from app.core.exceptions import ForbiddenError
from app.core.permissions import RequirePermission
from app.core.tenancy import set_current_tenant_id
from app.models.asignacion import Asignacion
from app.models.role import Permiso, Rol, RolPermiso
from app.models.usuario import Usuario


def _unique_code(base: str) -> str:
    return f"{base}_{uuid.uuid4().hex[:8]}"


class TestRequirePermission:
    async def test_sin_permiso_raises_forbidden(self, ensure_tables, tenant):
        set_current_tenant_id(tenant.id)
        usuario = Usuario(
            tenant_id=tenant.id,
            email="sinpermiso@test.com",
            password_hash="hash",
        )
        ensure_tables.add(usuario)
        await ensure_tables.commit()

        guard = RequirePermission(_unique_code("test_acceso"))
        with pytest.raises(ForbiddenError) as excinfo:
            await guard(user=usuario, db=ensure_tables)

    async def test_con_permiso_no_raise(self, ensure_tables, tenant):
        set_current_tenant_id(tenant.id)
        usuario = Usuario(
            tenant_id=tenant.id,
            email="conpermiso@test.com",
            password_hash="hash",
        )
        ensure_tables.add(usuario)
        await ensure_tables.commit()

        code_p = _unique_code("test_acceso")
        code_r = _unique_code("TEST_ROLE")

        rol = Rol(tenant_id=tenant.id, codigo=code_r, nombre="Test Role")
        ensure_tables.add(rol)
        await ensure_tables.flush()

        permiso = Permiso(
            codigo=code_p,
            modulo="test",
            accion="acceso",
            nombre="Test acceso",
        )
        ensure_tables.add(permiso)
        await ensure_tables.flush()

        ensure_tables.add(RolPermiso(rol_id=rol.id, permiso_id=permiso.id))
        await ensure_tables.flush()

        asignacion = Asignacion(
            tenant_id=tenant.id,
            usuario_id=usuario.id,
            rol=code_r,
            desde=date(2024, 1, 1),
        )
        ensure_tables.add(asignacion)
        await ensure_tables.commit()

        guard = RequirePermission(code_p)
        await guard(user=usuario, db=ensure_tables)

    async def test_permiso_no_existe_raises_forbidden(
        self, ensure_tables, tenant
    ):
        set_current_tenant_id(tenant.id)
        usuario = Usuario(
            tenant_id=tenant.id,
            email="noexiste@test.com",
            password_hash="hash",
        )
        ensure_tables.add(usuario)
        await ensure_tables.commit()

        guard = RequirePermission("noexiste:cosa")
        with pytest.raises(ForbiddenError):
            await guard(user=usuario, db=ensure_tables)
