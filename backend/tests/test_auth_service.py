import hashlib
import uuid
from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import select

from app.core.exceptions import UnauthorizedError
from app.core.security import (
    create_access_token,
    create_refresh_token,
    hash_password,
)
from app.core.tenancy import set_current_tenant_id
from app.models.session import SessionToken
from app.models.usuario import Usuario
from app.services.auth_service import AuthService


@pytest.fixture
async def usuario(ensure_tables, tenant):
    set_current_tenant_id(tenant.id)
    usuario = Usuario(
        tenant_id=tenant.id,
        email="user@test.com",
        password_hash=hash_password("secure-pass"),
        nombre="Test",
        apellido="User",
    )
    ensure_tables.add(usuario)
    await ensure_tables.commit()
    await ensure_tables.refresh(usuario)
    return usuario


class TestAuthenticate:
    async def test_valid_credentials_returns_usuario(self, ensure_tables, tenant, usuario):
        set_current_tenant_id(tenant.id)
        service = AuthService()
        result = await service.authenticate(
            ensure_tables, "user@test.com", "secure-pass"
        )
        assert result.id == usuario.id
        assert result.email == "user@test.com"

    async def test_wrong_password_raises(self, ensure_tables, tenant, usuario):
        set_current_tenant_id(tenant.id)
        service = AuthService()
        with pytest.raises(UnauthorizedError):
            await service.authenticate(ensure_tables, "user@test.com", "wrong-pass")

    async def test_nonexistent_email_raises(self, ensure_tables, tenant):
        set_current_tenant_id(tenant.id)
        service = AuthService()
        with pytest.raises(UnauthorizedError):
            await service.authenticate(
                ensure_tables, "nonexistent@test.com", "some-pass"
            )

    async def test_email_case_insensitive(self, ensure_tables, tenant, usuario):
        set_current_tenant_id(tenant.id)
        service = AuthService()
        result = await service.authenticate(
            ensure_tables, "User@Test.com", "secure-pass"
        )
        assert result.id == usuario.id

    async def test_soft_deleted_usuario_raises(self, ensure_tables, tenant):
        set_current_tenant_id(tenant.id)
        from datetime import datetime, timezone
        deleted = Usuario(
            tenant_id=tenant.id,
            email="deleted@test.com",
            password_hash=hash_password("pass"),
        )
        deleted.deleted_at = datetime.now(timezone.utc)
        ensure_tables.add(deleted)
        await ensure_tables.commit()

        service = AuthService()
        with pytest.raises(UnauthorizedError):
            await service.authenticate(ensure_tables, "deleted@test.com", "pass")


class TestCreateSession:
    async def test_creates_session_and_returns_tokens(
        self, ensure_tables, tenant, usuario
    ):
        set_current_tenant_id(tenant.id)
        service = AuthService()
        access_token, refresh_token = await service.create_session(
            ensure_tables, usuario
        )
        assert access_token is not None
        assert refresh_token is not None
        assert len(access_token) > 20
        assert len(refresh_token) > 20

        refresh_hash = hashlib.sha256(refresh_token.encode()).hexdigest()
        stmt = select(SessionToken).where(
            SessionToken.refresh_hash == refresh_hash
        )
        result = await ensure_tables.execute(stmt)
        session = result.scalar_one()
        assert session.user_id == usuario.id
        assert session.revoked_at is None


class TestRefreshAccessToken:
    async def test_refresh_rotates_tokens(self, ensure_tables, tenant, usuario):
        set_current_tenant_id(tenant.id)
        service = AuthService()
        _, refresh_token = await service.create_session(ensure_tables, usuario)
        await ensure_tables.commit()

        new_access, new_refresh = await service.refresh_access_token(
            ensure_tables, refresh_token
        )
        assert new_access != ""
        assert new_refresh != refresh_token

        # old token should be revoked
        old_hash = hashlib.sha256(refresh_token.encode()).hexdigest()
        stmt = select(SessionToken).where(
            SessionToken.refresh_hash == old_hash
        )
        result = await ensure_tables.execute(stmt)
        old_session = result.scalar_one()
        assert old_session.revoked_at is not None

    async def test_reused_refresh_revokes_all(
        self, ensure_tables, tenant, usuario
    ):
        set_current_tenant_id(tenant.id)
        service = AuthService()
        _, refresh_token = await service.create_session(ensure_tables, usuario)
        await ensure_tables.commit()

        # First refresh is OK
        await service.refresh_access_token(ensure_tables, refresh_token)
        await ensure_tables.commit()

        # Second reuse should revoke all
        with pytest.raises(UnauthorizedError):
            await service.refresh_access_token(ensure_tables, refresh_token)
        await ensure_tables.commit()

        # All sessions for usuario should be revoked
        stmt = select(SessionToken).where(
            SessionToken.user_id == usuario.id,
            SessionToken.revoked_at.is_(None),
        )
        result = await ensure_tables.execute(stmt)
        active = result.scalars().all()
        assert len(active) == 0

    async def test_expired_refresh_raises(self, ensure_tables, tenant, usuario):
        set_current_tenant_id(tenant.id)
        from app.core.config import Settings
        settings = Settings()
        refresh_token = create_refresh_token(
            {"sub": str(usuario.id), "tenant_id": str(usuario.tenant_id)},
            settings.SECRET_KEY,
            expires_minutes=-1,
        )
        service = AuthService()
        with pytest.raises(UnauthorizedError):
            await service.refresh_access_token(ensure_tables, refresh_token)

    async def test_access_token_rejected_as_refresh(
        self, ensure_tables, tenant, usuario
    ):
        set_current_tenant_id(tenant.id)
        from app.core.config import Settings
        settings = Settings()
        access_token = create_access_token(
            {"sub": str(usuario.id), "tenant_id": str(usuario.tenant_id)},
            settings.SECRET_KEY,
        )
        service = AuthService()
        with pytest.raises(UnauthorizedError):
            await service.refresh_access_token(ensure_tables, access_token)


class TestRevokeSession:
    async def test_revoke_marks_revoked(self, ensure_tables, tenant, usuario):
        set_current_tenant_id(tenant.id)
        service = AuthService()
        _, refresh = await service.create_session(ensure_tables, usuario)
        await ensure_tables.commit()

        await service.revoke_session(ensure_tables, refresh)
        await ensure_tables.commit()

        refresh_hash = hashlib.sha256(refresh.encode()).hexdigest()
        stmt = select(SessionToken).where(
            SessionToken.refresh_hash == refresh_hash
        )
        result = await ensure_tables.execute(stmt)
        session = result.scalar_one()
        assert session.revoked_at is not None


class TestTwoFAEnrol:
    async def test_enrol_generates_uri(self, ensure_tables, tenant, usuario):
        set_current_tenant_id(tenant.id)
        service = AuthService()
        uri = service.enrol_2fa(usuario)
        assert uri.startswith("otpauth://")
        assert "user" in uri
        assert "activia-trace" in uri
        assert usuario.totp_secret is not None

    async def test_verify_enrol_with_valid_code(
        self, ensure_tables, tenant, usuario
    ):
        set_current_tenant_id(tenant.id)
        service = AuthService()
        service.enrol_2fa(usuario)
        assert usuario.totp_enabled is False

        import pyotp
        from app.core.config import Settings
        from app.core.security import Cipher
        settings = Settings()
        cipher = Cipher(settings.ENCRYPTION_KEY)
        secret = cipher.decrypt(usuario.totp_secret)
        code = pyotp.TOTP(secret).now()

        result = await service.verify_2fa_enrol(ensure_tables, usuario, code)
        assert result is True
        assert usuario.totp_enabled is True


class TestTwoFAComplete:
    async def test_pre_auth_exchanged_for_tokens(
        self, ensure_tables, tenant, usuario
    ):
        set_current_tenant_id(tenant.id)
        service = AuthService()
        service.enrol_2fa(usuario)

        # Initiate 2FA (simulates login gate)
        pre_auth = service.initiate_2fa(usuario)
        assert pre_auth is not None

        # Generate valid TOTP code
        import pyotp
        from app.core.config import Settings
        from app.core.security import Cipher
        settings = Settings()
        cipher = Cipher(settings.ENCRYPTION_KEY)
        secret = cipher.decrypt(usuario.totp_secret)
        code = pyotp.TOTP(secret).now()

        access, refresh = await service.complete_2fa(
            ensure_tables, pre_auth, code
        )
        assert access is not None
        assert refresh is not None

    async def test_invalid_totp_raises(
        self, ensure_tables, tenant, usuario
    ):
        set_current_tenant_id(tenant.id)
        service = AuthService()
        service.enrol_2fa(usuario)
        pre_auth = service.initiate_2fa(usuario)

        with pytest.raises(UnauthorizedError):
            await service.complete_2fa(ensure_tables, pre_auth, "000000")


class TestPasswordReset:
    async def test_initiate_and_reset(self, ensure_tables, tenant, usuario):
        set_current_tenant_id(tenant.id)
        service = AuthService()
        token = await service.initiate_password_reset(
            ensure_tables, "user@test.com"
        )
        assert token is not None

        old_hash = usuario.password_hash
        await service.reset_password(ensure_tables, token, "new-secure-pass")
        assert usuario.password_hash != old_hash

    async def test_invalid_token_raises(self, ensure_tables, tenant, usuario):
        set_current_tenant_id(tenant.id)
        service = AuthService()
        with pytest.raises(UnauthorizedError):
            await service.reset_password(ensure_tables, "invalid-token", "new-pass")

    async def test_token_one_time_use(self, ensure_tables, tenant, usuario):
        set_current_tenant_id(tenant.id)
        service = AuthService()
        token = await service.initiate_password_reset(ensure_tables, "user@test.com")
        await service.reset_password(ensure_tables, token, "new-pass-1")
        with pytest.raises(UnauthorizedError):
            await service.reset_password(ensure_tables, token, "new-pass-2")
