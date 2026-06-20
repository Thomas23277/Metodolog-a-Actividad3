import uuid

import pytest
from sqlalchemy.ext.asyncio import async_sessionmaker, AsyncSession

from app.core.dependencies import set_session_factory
from app.core.security import hash_password
from app.models.usuario import Usuario


@pytest.fixture(autouse=True)
async def setup_tables(ensure_tables):
    return ensure_tables


@pytest.fixture(autouse=True)
def clear_rate_limit():
    from app.core.rate_limit import _attempts
    _attempts.clear()


@pytest.fixture(autouse=True)
async def override_session_factory(db_session):
    factory = async_sessionmaker(
        db_session.bind, class_=AsyncSession, expire_on_commit=False
    )
    set_session_factory(factory)
    yield
    set_session_factory(None)


@pytest.fixture
async def seeded_tenant(ensure_tables):
    from app.models.tenant import Tenant
    unique = uuid.uuid4().hex[:8]
    tenant = Tenant(
        nombre=f"Auth Test {unique}",
        slug=f"auth-test-{unique}",
    )
    ensure_tables.add(tenant)
    await ensure_tables.commit()
    await ensure_tables.refresh(tenant)
    return tenant


@pytest.fixture
async def seeded_usuario(ensure_tables, seeded_tenant):
    usuario = Usuario(
        tenant_id=seeded_tenant.id,
        email="auth-test@example.com",
        password_hash=hash_password("test-pass-123"),
        nombre="Auth",
        apellido="Test",
    )
    ensure_tables.add(usuario)
    await ensure_tables.commit()
    await ensure_tables.refresh(usuario)
    return usuario


class TestLoginEndpoint:
    async def test_login_with_valid_credentials_returns_tokens(
        self, async_client, seeded_tenant, seeded_usuario
    ):
        response = await async_client.post(
            "/api/v1/auth/login",
            json={
                "email": "auth-test@example.com",
                "password": "test-pass-123",
                "tenant_slug": seeded_tenant.slug,
            },
        )
        assert response.status_code == 200
        body = response.json()
        assert "access_token" in body
        assert "refresh_token" in body
        assert body["token_type"] == "bearer"
        assert body["requires_2fa"] is False

    async def test_login_with_wrong_password_returns_401(
        self, async_client, seeded_tenant, seeded_usuario
    ):
        response = await async_client.post(
            "/api/v1/auth/login",
            json={
                "email": "auth-test@example.com",
                "password": "wrong-password",
                "tenant_slug": seeded_tenant.slug,
            },
        )
        assert response.status_code == 401

    async def test_login_with_nonexistent_email_returns_401(
        self, async_client, seeded_tenant
    ):
        response = await async_client.post(
            "/api/v1/auth/login",
            json={
                "email": "noone@example.com",
                "password": "some-pass",
                "tenant_slug": seeded_tenant.slug,
            },
        )
        assert response.status_code == 401

    async def test_login_missing_fields_returns_422(
        self, async_client, seeded_tenant
    ):
        response = await async_client.post(
            "/api/v1/auth/login",
            json={},
        )
        assert response.status_code == 422


class TestRefreshEndpoint:
    async def test_refresh_valid_token_returns_new_pair(
        self, async_client, seeded_tenant, seeded_usuario
    ):
        login_resp = await async_client.post(
            "/api/v1/auth/login",
            json={
                "email": "auth-test@example.com",
                "password": "test-pass-123",
                "tenant_slug": seeded_tenant.slug,
            },
        )
        refresh_token = login_resp.json()["refresh_token"]

        resp = await async_client.post(
            "/api/v1/auth/refresh",
            json={"refresh_token": refresh_token},
        )
        assert resp.status_code == 200
        body = resp.json()
        assert "access_token" in body
        assert "refresh_token" in body

    async def test_refresh_with_revoked_token_returns_401(
        self, async_client, seeded_tenant, seeded_usuario
    ):
        login_resp = await async_client.post(
            "/api/v1/auth/login",
            json={
                "email": "auth-test@example.com",
                "password": "test-pass-123",
                "tenant_slug": seeded_tenant.slug,
            },
        )
        refresh_token = login_resp.json()["refresh_token"]

        # First refresh consumes it
        await async_client.post(
            "/api/v1/auth/refresh",
            json={"refresh_token": refresh_token},
        )

        # Second refresh should fail
        resp = await async_client.post(
            "/api/v1/auth/refresh",
            json={"refresh_token": refresh_token},
        )
        assert resp.status_code == 401


class TestLogoutEndpoint:
    async def test_logout_revokes_session(
        self, async_client, seeded_tenant, seeded_usuario
    ):
        login_resp = await async_client.post(
            "/api/v1/auth/login",
            json={
                "email": "auth-test@example.com",
                "password": "test-pass-123",
                "tenant_slug": seeded_tenant.slug,
            },
        )
        refresh_token = login_resp.json()["refresh_token"]

        resp = await async_client.post(
            "/api/v1/auth/logout",
            json={"refresh_token": refresh_token},
        )
        assert resp.status_code == 200
        assert resp.json()["message"] == "Logged out successfully"

        # Using the logged-out refresh should fail
        refresh_resp = await async_client.post(
            "/api/v1/auth/refresh",
            json={"refresh_token": refresh_token},
        )
        assert refresh_resp.status_code == 401


class TestForgotResetEndpoint:
    async def test_forgot_returns_token(
        self, async_client, seeded_tenant, seeded_usuario
    ):
        resp = await async_client.post(
            "/api/v1/auth/forgot",
            json={"email": "auth-test@example.com"},
            headers={"X-Tenant-ID": str(seeded_tenant.id)},
        )
        assert resp.status_code == 200
        body = resp.json()
        assert "token" in body
        assert body["token"] is not None

    async def test_reset_with_valid_token_works(
        self, async_client, seeded_tenant, seeded_usuario
    ):
        forgot_resp = await async_client.post(
            "/api/v1/auth/forgot",
            json={"email": "auth-test@example.com"},
            headers={"X-Tenant-ID": str(seeded_tenant.id)},
        )
        reset_token = forgot_resp.json()["token"]

        resp = await async_client.post(
            "/api/v1/auth/reset",
            json={
                "token": reset_token,
                "new_password": "new-secure-pass-456",
            },
        )
        assert resp.status_code == 200
        assert resp.json()["message"] == "Password reset successfully"

        # Login with new password
        login_resp = await async_client.post(
            "/api/v1/auth/login",
            json={
                "email": "auth-test@example.com",
                "password": "new-secure-pass-456",
                "tenant_slug": seeded_tenant.slug,
            },
        )
        assert login_resp.status_code == 200
