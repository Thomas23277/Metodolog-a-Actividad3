import uuid

import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.models.role import Permiso, Rol, RolPermiso


def _unique_code(base: str) -> str:
    return f"{base}_{uuid.uuid4().hex[:8]}"


class TestRolModel:
    async def test_create_rol_persists_and_retrieves(self, ensure_tables, tenant):
        code = _unique_code("PROFESOR")
        rol = Rol(
            tenant_id=tenant.id,
            codigo=code,
            nombre="Profesor",
            descripcion="Docente a cargo de materias",
        )
        ensure_tables.add(rol)
        await ensure_tables.commit()
        await ensure_tables.refresh(rol)

        assert rol.id is not None
        assert rol.codigo == code
        assert rol.nombre == "Profesor"
        assert rol.descripcion == "Docente a cargo de materias"

    async def test_rol_descripcion_opcional(self, ensure_tables, tenant):
        code = _unique_code("ALUMNO")
        rol = Rol(
            tenant_id=tenant.id,
            codigo=code,
            nombre="Alumno",
        )
        ensure_tables.add(rol)
        await ensure_tables.commit()
        await ensure_tables.refresh(rol)
        assert rol.descripcion is None


class TestPermisoModel:
    async def test_create_permiso_persists_and_retrieves(self, ensure_tables):
        code = _unique_code("test_model_crear")
        permiso = Permiso(
            codigo=code,
            modulo="test_model",
            accion="crear",
            nombre="Test crear permiso",
            scope_propio=True,
        )
        ensure_tables.add(permiso)
        await ensure_tables.commit()
        await ensure_tables.refresh(permiso)

        assert permiso.id is not None
        assert permiso.codigo == code
        assert permiso.modulo == "test_model"
        assert permiso.accion == "crear"
        assert permiso.scope_propio is True

    async def test_permiso_codigo_unique_global(self, ensure_tables):
        code = _unique_code("test_unique")
        p1 = Permiso(
            codigo=code,
            modulo="test",
            accion="unique",
            nombre="Test unique",
        )
        ensure_tables.add(p1)
        await ensure_tables.commit()

        p2 = Permiso(
            codigo=code,
            modulo="test",
            accion="unique",
            nombre="Duplicate",
        )
        ensure_tables.add(p2)
        with pytest.raises(IntegrityError):
            await ensure_tables.commit()
        await ensure_tables.rollback()

    async def test_scope_propio_flag_persists(self, ensure_tables):
        code_t = _unique_code("scope_true")
        code_f = _unique_code("scope_false")
        p_true = Permiso(
            codigo=code_t,
            modulo="scope",
            accion="true",
            nombre="Scope True",
            scope_propio=True,
        )
        p_false = Permiso(
            codigo=code_f,
            modulo="scope",
            accion="false",
            nombre="Scope False",
            scope_propio=False,
        )
        ensure_tables.add(p_true)
        ensure_tables.add(p_false)
        await ensure_tables.commit()

        stmt_t = select(Permiso).where(Permiso.codigo == code_t)
        result_t = await ensure_tables.execute(stmt_t)
        assert result_t.scalar_one().scope_propio is True

        stmt_f = select(Permiso).where(Permiso.codigo == code_f)
        result_f = await ensure_tables.execute(stmt_f)
        assert result_f.scalar_one().scope_propio is False


class TestRolPermisoModel:
    async def test_assign_permiso_to_rol_and_read(self, ensure_tables, tenant):
        code_r = _unique_code("ADMIN")
        code_p = _unique_code("test_gestionar")
        rol = Rol(tenant_id=tenant.id, codigo=code_r, nombre="Administrador")
        ensure_tables.add(rol)
        await ensure_tables.flush()

        permiso = Permiso(
            codigo=code_p,
            modulo="test",
            accion="gestionar",
            nombre="Gestionar test",
        )
        ensure_tables.add(permiso)
        await ensure_tables.flush()

        rp = RolPermiso(rol_id=rol.id, permiso_id=permiso.id)
        ensure_tables.add(rp)
        await ensure_tables.commit()

        stmt = (
            select(Permiso)
            .join(RolPermiso, RolPermiso.permiso_id == Permiso.id)
            .where(RolPermiso.rol_id == rol.id)
        )
        result = await ensure_tables.execute(stmt)
        permisos = result.scalars().all()
        assert len(permisos) == 1
        assert permisos[0].codigo == code_p
