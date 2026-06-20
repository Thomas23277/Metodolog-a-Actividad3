import uuid

import pytest

from app.core.exceptions import AppException, NotFoundException
from app.core.security import hash_password
from app.core.tenancy import set_current_tenant_id
from app.models.usuario import Usuario
from app.services.usuario_service import UsuarioService


@pytest.fixture
async def usuario(ensure_tables, tenant):
    set_current_tenant_id(tenant.id)
    obj = Usuario(
        tenant_id=tenant.id,
        email="svc@test.com",
        password_hash=hash_password("pass1234"),
        nombre="Svc",
        apellido="Test",
    )
    ensure_tables.add(obj)
    await ensure_tables.commit()
    await ensure_tables.refresh(obj)
    return obj


class TestUsuarioServiceCreate:
    async def test_create_persists_and_hashes_password(
        self, ensure_tables, tenant
    ):
        set_current_tenant_id(tenant.id)
        svc = UsuarioService(ensure_tables)
        obj = await svc.create(
            email="new@test.com",
            password="my-secure-pass",
            nombre="New",
            apellido="User",
        )
        assert obj.id is not None
        assert obj.email == "new@test.com"
        assert obj.password_hash != "my-secure-pass"
        assert obj.nombre == "New"

    async def test_create_encrypts_pii(self, ensure_tables, tenant):
        set_current_tenant_id(tenant.id)
        svc = UsuarioService(ensure_tables)
        obj = await svc.create(
            email="pii@test.com",
            password="pass1234",
            dni="12345678",
            cuil="20-12345678-9",
        )
        assert obj.dni != "12345678"
        assert obj.cuil != "20-12345678-9"
        assert obj.dni is not None

    async def test_create_duplicate_email_raises(
        self, ensure_tables, tenant, usuario
    ):
        set_current_tenant_id(tenant.id)
        svc = UsuarioService(ensure_tables)
        with pytest.raises(AppException) as exc:
            await svc.create(
                email="svc@test.com",
                password="pass1234",
            )
        assert "email" in str(exc.value.message).lower()

    async def test_create_normalizes_email(self, ensure_tables, tenant):
        set_current_tenant_id(tenant.id)
        svc = UsuarioService(ensure_tables)
        obj = await svc.create(
            email="UPPER@TEST.COM",
            password="pass1234",
        )
        assert obj.email == "upper@test.com"


class TestUsuarioServiceGet:
    async def test_get_returns_decrypted_pii(
        self, ensure_tables, tenant
    ):
        set_current_tenant_id(tenant.id)
        svc = UsuarioService(ensure_tables)
        obj = await svc.create(
            email="decrypt@test.com",
            password="pass1234",
            dni="87654321",
            cbu="1234567890123456789012",
        )
        fetched = await svc.get(obj.id)
        assert fetched.dni == "87654321"
        assert fetched.cbu == "1234567890123456789012"

    async def test_get_nonexistent_raises(self, ensure_tables, tenant):
        set_current_tenant_id(tenant.id)
        svc = UsuarioService(ensure_tables)
        with pytest.raises(NotFoundException):
            await svc.get(uuid.uuid4())


class TestUsuarioServiceUpdate:
    async def test_update_changes_fields(self, ensure_tables, tenant, usuario):
        set_current_tenant_id(tenant.id)
        svc = UsuarioService(ensure_tables)
        obj = await svc.update(usuario.id, nombre="Updated", apellido="Name")
        assert obj.nombre == "Updated"
        assert obj.apellido == "Name"

    async def test_update_encrypts_pii(self, ensure_tables, tenant, usuario):
        set_current_tenant_id(tenant.id)
        svc = UsuarioService(ensure_tables)
        obj = await svc.update(usuario.id, dni="99999999")
        assert obj.dni != "99999999"

        fetched = await svc.get(usuario.id)
        assert fetched.dni == "99999999"


class TestUsuarioServiceList:
    async def test_list_returns_all_active(
        self, ensure_tables, tenant, usuario
    ):
        set_current_tenant_id(tenant.id)
        svc = UsuarioService(ensure_tables)
        results = await svc.list()
        ids = [r.id for r in results]
        assert usuario.id in ids


class TestUsuarioServiceDelete:
    async def test_delete_soft_deletes(self, ensure_tables, tenant, usuario):
        set_current_tenant_id(tenant.id)
        svc = UsuarioService(ensure_tables)
        await svc.delete(usuario.id)
        assert usuario.deleted_at is not None

    async def test_get_deleted_raises(self, ensure_tables, tenant, usuario):
        set_current_tenant_id(tenant.id)
        svc = UsuarioService(ensure_tables)
        await svc.delete(usuario.id)
        with pytest.raises(NotFoundException):
            await svc.get(usuario.id)
