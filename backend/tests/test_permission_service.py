import uuid
from datetime import date

import pytest

from app.core.tenancy import set_current_tenant_id
from app.models.asignacion import Asignacion
from app.models.role import Permiso, Rol, RolPermiso
from app.models.usuario import Usuario
from app.services.permission_service import PermissionService


def _unique_code(base: str) -> str:
    return f"{base}_{uuid.uuid4().hex[:8]}"


@pytest.fixture
async def roles_y_permisos(ensure_tables, tenant):
    set_current_tenant_id(tenant.id)
    code_prof = _unique_code("PROFESOR")
    code_coord = _unique_code("COORDINADOR")
    code_alum = _unique_code("ALUMNO")

    profesor = Rol(tenant_id=tenant.id, codigo=code_prof, nombre="Profesor")
    coordinador = Rol(tenant_id=tenant.id, codigo=code_coord, nombre="Coordinador")
    alumno = Rol(tenant_id=tenant.id, codigo=code_alum, nombre="Alumno")
    ensure_tables.add_all([profesor, coordinador, alumno])
    await ensure_tables.flush()

    p_importar = Permiso(
        codigo=_unique_code("test_svc_importar"),
        modulo="test_svc",
        accion="importar",
        nombre="Importar test",
        scope_propio=True,
    )
    p_publicar = Permiso(
        codigo=_unique_code("test_svc_publicar"),
        modulo="test_svc",
        accion="publicar",
        nombre="Publicar test",
        scope_propio=False,
    )
    p_ver_estado = Permiso(
        codigo=_unique_code("test_svc_ver"),
        modulo="test_svc",
        accion="ver",
        nombre="Ver test",
        scope_propio=True,
    )
    ensure_tables.add_all([p_importar, p_publicar, p_ver_estado])
    await ensure_tables.flush()

    ensure_tables.add(RolPermiso(rol_id=profesor.id, permiso_id=p_importar.id))
    ensure_tables.add(RolPermiso(rol_id=coordinador.id, permiso_id=p_importar.id))
    ensure_tables.add(RolPermiso(rol_id=coordinador.id, permiso_id=p_publicar.id))
    ensure_tables.add(RolPermiso(rol_id=alumno.id, permiso_id=p_ver_estado.id))
    await ensure_tables.commit()

    return {
        "profesor": profesor,
        "coordinador": coordinador,
        "alumno": alumno,
        "p_importar": p_importar,
        "p_publicar": p_publicar,
        "p_ver_estado": p_ver_estado,
    }


@pytest.fixture
async def usuario_con_rol(ensure_tables, tenant, roles_y_permisos):
    set_current_tenant_id(tenant.id)
    usuario = Usuario(
        tenant_id=tenant.id,
        email="prof@test.com",
        password_hash="hash",
    )
    ensure_tables.add(usuario)
    await ensure_tables.flush()

    asignacion = Asignacion(
        tenant_id=tenant.id,
        usuario_id=usuario.id,
        rol=roles_y_permisos["profesor"].codigo,
        desde=date(2024, 1, 1),
    )
    ensure_tables.add(asignacion)
    await ensure_tables.commit()
    return usuario


class TestGetPermissionsByRole:
    async def test_rol_con_permiso_retorna_el_codigo(
        self, ensure_tables, roles_y_permisos
    ):
        svc = PermissionService(ensure_tables)
        permisos = await svc.get_permissions_by_role(roles_y_permisos["profesor"].id)
        assert roles_y_permisos["p_importar"].codigo in permisos
        assert roles_y_permisos["p_publicar"].codigo not in permisos

    async def test_rol_sin_permisos_retorna_vacio(self, ensure_tables, tenant):
        set_current_tenant_id(tenant.id)
        code = _unique_code("SIN_PERMISOS")
        rol = Rol(tenant_id=tenant.id, codigo=code, nombre="Sin permisos")
        ensure_tables.add(rol)
        await ensure_tables.commit()

        svc = PermissionService(ensure_tables)
        permisos = await svc.get_permissions_by_role(rol.id)
        assert permisos == set()

    async def test_union_de_roles(self, ensure_tables, roles_y_permisos):
        svc = PermissionService(ensure_tables)
        p_prof = await svc.get_permissions_by_role(roles_y_permisos["profesor"].id)
        p_coord = await svc.get_permissions_by_role(roles_y_permisos["coordinador"].id)
        union = p_prof | p_coord
        assert roles_y_permisos["p_importar"].codigo in union
        assert roles_y_permisos["p_publicar"].codigo in union
        assert roles_y_permisos["p_ver_estado"].codigo not in union


class TestGetUserPermissions:
    async def test_usuario_con_asignacion_tiene_permisos(
        self, ensure_tables, roles_y_permisos, usuario_con_rol
    ):
        svc = PermissionService(ensure_tables)
        permisos = await svc.get_user_permissions(usuario_con_rol.id)
        assert roles_y_permisos["p_importar"].codigo in permisos
        assert roles_y_permisos["p_publicar"].codigo not in permisos

    async def test_usuario_sin_asignacion_no_tiene_permisos(
        self, ensure_tables, tenant
    ):
        set_current_tenant_id(tenant.id)
        usuario = Usuario(
            tenant_id=tenant.id,
            email="sinasignacion@test.com",
            password_hash="hash",
        )
        ensure_tables.add(usuario)
        await ensure_tables.commit()

        svc = PermissionService(ensure_tables)
        permisos = await svc.get_user_permissions(usuario.id)
        assert permisos == set()

    async def test_asignacion_expirada_no_otorga_permisos(
        self, ensure_tables, tenant, roles_y_permisos
    ):
        set_current_tenant_id(tenant.id)
        usuario = Usuario(
            tenant_id=tenant.id,
            email="expirado@test.com",
            password_hash="hash",
        )
        ensure_tables.add(usuario)
        await ensure_tables.flush()

        asignacion = Asignacion(
            tenant_id=tenant.id,
            usuario_id=usuario.id,
            rol=roles_y_permisos["profesor"].codigo,
            desde=date(2023, 1, 1),
            hasta=date(2023, 12, 31),
        )
        ensure_tables.add(asignacion)
        await ensure_tables.commit()

        svc = PermissionService(ensure_tables)
        permisos = await svc.get_user_permissions(usuario.id)
        assert permisos == set()


class TestAssignAndRemove:
    async def test_assign_permiso_to_role(self, ensure_tables, tenant):
        set_current_tenant_id(tenant.id)
        code_r = _unique_code("TEST")
        code_p = _unique_code("test_accion")
        rol = Rol(tenant_id=tenant.id, codigo=code_r, nombre="Test")
        ensure_tables.add(rol)
        await ensure_tables.flush()

        permiso = Permiso(
            codigo=code_p,
            modulo="test",
            accion="accion",
            nombre="Test accion",
        )
        ensure_tables.add(permiso)
        await ensure_tables.flush()

        svc = PermissionService(ensure_tables)
        await svc.assign_permission_to_role(rol.id, permiso.id)

        permisos = await svc.get_permissions_by_role(rol.id)
        assert code_p in permisos

    async def test_remove_permiso_from_role(self, ensure_tables, tenant):
        set_current_tenant_id(tenant.id)
        code_r = _unique_code("TEST2")
        code_p = _unique_code("test_remover")
        rol = Rol(tenant_id=tenant.id, codigo=code_r, nombre="Test 2")
        ensure_tables.add(rol)
        await ensure_tables.flush()

        permiso = Permiso(
            codigo=code_p,
            modulo="test",
            accion="remover",
            nombre="Test remover",
        )
        ensure_tables.add(permiso)
        await ensure_tables.flush()

        svc = PermissionService(ensure_tables)
        await svc.assign_permission_to_role(rol.id, permiso.id)
        assert code_p in await svc.get_permissions_by_role(rol.id)

        await svc.remove_permission_from_role(rol.id, permiso.id)
        assert code_p not in await svc.get_permissions_by_role(rol.id)


class TestUserPermissions:
    async def test_permiso_no_existe_en_db_retorna_false(
        self, ensure_tables, tenant
    ):
        set_current_tenant_id(tenant.id)
        svc = PermissionService(ensure_tables)
        result = await svc.user_has_permission(uuid.uuid4(), "noexiste:accion")
        assert result is False
