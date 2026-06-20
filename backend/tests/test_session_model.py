import hashlib
import uuid
from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import select

from app.core.tenancy import set_current_tenant_id
from app.models.session import SessionToken
from app.models.usuario import Usuario


@pytest.fixture
async def usuario(ensure_tables, tenant):
    set_current_tenant_id(tenant.id)
    usuario = Usuario(
        tenant_id=tenant.id, email="session@test.com", password_hash="hash"
    )
    ensure_tables.add(usuario)
    await ensure_tables.commit()
    await ensure_tables.refresh(usuario)
    return usuario


class TestSessionTokenCreate:
    async def test_create_session_persists(self, ensure_tables, tenant, usuario):
        refresh_hash = hashlib.sha256(b"test-token").hexdigest()
        expires = datetime.now(timezone.utc) + timedelta(hours=24)
        session = SessionToken(
            tenant_id=tenant.id,
            user_id=usuario.id,
            refresh_hash=refresh_hash,
            expires_at=expires,
        )
        ensure_tables.add(session)
        await ensure_tables.commit()
        await ensure_tables.refresh(session)

        assert session.id is not None
        assert session.refresh_hash == refresh_hash
        assert session.revoked_at is None
        assert session.user_id == usuario.id
        assert session.created_at is not None


class TestSessionTokenRevoke:
    async def test_revoke_sets_revoked_at(self, ensure_tables, tenant, usuario):
        refresh_hash = hashlib.sha256(b"revoke-token").hexdigest()
        expires = datetime.now(timezone.utc) + timedelta(hours=1)
        session = SessionToken(
            tenant_id=tenant.id,
            user_id=usuario.id,
            refresh_hash=refresh_hash,
            expires_at=expires,
        )
        ensure_tables.add(session)
        await ensure_tables.commit()
        await ensure_tables.refresh(session)

        now = datetime.now(timezone.utc)
        session.revoked_at = now
        await ensure_tables.commit()

        stmt = select(SessionToken).where(SessionToken.id == session.id)
        result = await ensure_tables.execute(stmt)
        fetched = result.scalar_one()
        assert fetched.revoked_at is not None

    async def test_expired_session_queryable(self, ensure_tables, tenant, usuario):
        import uuid
        unique_hash = hashlib.sha256(f"expired-{uuid.uuid4()}".encode()).hexdigest()
        expires = datetime.now(timezone.utc) - timedelta(hours=1)
        session = SessionToken(
            tenant_id=tenant.id,
            user_id=usuario.id,
            refresh_hash=unique_hash,
            expires_at=expires,
        )
        ensure_tables.add(session)
        await ensure_tables.commit()

        stmt = select(SessionToken).where(
            SessionToken.refresh_hash == unique_hash
        )
        result = await ensure_tables.execute(stmt)
        fetched = result.scalar_one()
        assert fetched.expires_at < datetime.now(timezone.utc)
