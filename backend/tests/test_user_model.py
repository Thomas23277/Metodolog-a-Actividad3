import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.core.tenancy import set_current_tenant_id
from app.models.usuario import Usuario


class TestUsuarioModelCreate:
    async def test_create_usuario_persists_and_retrieves(
        self, ensure_tables, tenant
    ):
        set_current_tenant_id(tenant.id)
        usuario = Usuario(
            tenant_id=tenant.id,
            email="test@example.com",
            password_hash="argon2hash",
            nombre="John",
            apellido="Doe",
        )
        ensure_tables.add(usuario)
        await ensure_tables.commit()
        await ensure_tables.refresh(usuario)

        assert usuario.id is not None
        assert usuario.email == "test@example.com"
        assert usuario.nombre == "John"
        assert usuario.apellido == "Doe"
        assert usuario.totp_enabled is False
        assert usuario.totp_secret is None
        assert usuario.created_at is not None
        assert usuario.updated_at is not None

    async def test_email_normalized_to_lowercase(
        self, ensure_tables, tenant
    ):
        set_current_tenant_id(tenant.id)
        usuario = Usuario(
            tenant_id=tenant.id,
            email="Test@Example.Com",
            password_hash="hash",
        )
        ensure_tables.add(usuario)
        await ensure_tables.commit()
        await ensure_tables.refresh(usuario)
        assert usuario.email == "test@example.com"

    async def test_email_duplicate_in_same_tenant_raises(
        self, ensure_tables, tenant
    ):
        set_current_tenant_id(tenant.id)
        u1 = Usuario(tenant_id=tenant.id, email="dup@test.com", password_hash="hash")
        ensure_tables.add(u1)
        await ensure_tables.commit()

        u2 = Usuario(tenant_id=tenant.id, email="dup@test.com", password_hash="hash2")
        ensure_tables.add(u2)
        with pytest.raises(IntegrityError):
            await ensure_tables.commit()
        await ensure_tables.rollback()

    async def test_same_email_different_tenant_ok(
        self, ensure_tables, tenant
    ):
        set_current_tenant_id(tenant.id)
        u1 = Usuario(tenant_id=tenant.id, email="shared@test.com", password_hash="hash")
        ensure_tables.add(u1)
        await ensure_tables.commit()

        import uuid
        from app.models.tenant import Tenant
        unique = uuid.uuid4().hex[:8]
        tenant2 = Tenant(
            nombre="Other", slug=f"other-unique-{unique}"
        )
        ensure_tables.add(tenant2)
        await ensure_tables.commit()

        u2 = Usuario(
            tenant_id=tenant2.id, email="shared@test.com", password_hash="hash2"
        )
        ensure_tables.add(u2)
        await ensure_tables.commit()
        await ensure_tables.refresh(u2)
        assert u2.email == "shared@test.com"
        assert u2.tenant_id != u1.tenant_id


class TestUsuarioSoftDelete:
    async def test_soft_delete_sets_deleted_at(
        self, ensure_tables, tenant
    ):
        set_current_tenant_id(tenant.id)
        usuario = Usuario(
            tenant_id=tenant.id, email="delete@test.com", password_hash="hash"
        )
        ensure_tables.add(usuario)
        await ensure_tables.commit()
        await ensure_tables.refresh(usuario)

        from datetime import datetime, timezone
        usuario.deleted_at = datetime.now(timezone.utc)
        await ensure_tables.commit()

        stmt = select(Usuario).where(Usuario.id == usuario.id)
        result = await ensure_tables.execute(stmt)
        fetched = result.scalar_one()
        assert fetched.deleted_at is not None
