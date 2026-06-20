from collections.abc import AsyncGenerator

import pytest
import pytest_asyncio
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine


@pytest.fixture(scope="session")
def settings():
    from app.core.config import Settings
    return Settings()


@pytest.fixture(scope="session")
def app() -> FastAPI:
    from app.main import create_app
    return create_app()


@pytest_asyncio.fixture(scope="function")
async def async_client(app: FastAPI) -> AsyncGenerator[AsyncClient, None]:
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        yield client


@pytest_asyncio.fixture(scope="function")
async def db_session(settings) -> AsyncGenerator[AsyncSession, None]:
    from sqlalchemy import text
    engine = create_async_engine(
        settings.DATABASE_URL,
        echo=False,
        pool_size=5,
        max_overflow=0,
    )
    try:
        async with engine.connect() as conn:
            await conn.execute(text("SELECT 1"))
    except Exception:
        await engine.dispose()
        pytest.skip("PostgreSQL not available — run with docker-compose")

    factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    async with factory() as session:
        try:
            yield session
        finally:
            await session.close()
    await engine.dispose()


@pytest_asyncio.fixture(scope="function")
async def ensure_tables(db_session: AsyncSession) -> AsyncSession:
    from app.core.database import Base
    from app.models import Tenant  # noqa: F401 — ensure metadata populated
    async with db_session.bind.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    # clean any stale session_tokens before fixing the FK
    async with db_session.bind.begin() as conn:
        from sqlalchemy import text
        await conn.execute(text("DELETE FROM session_tokens"))
        await conn.execute(text(
            "ALTER TABLE session_tokens DROP CONSTRAINT IF EXISTS session_tokens_user_id_fkey"
        ))
        await conn.execute(text(
            "ALTER TABLE session_tokens ADD CONSTRAINT session_tokens_user_id_fkey "
            "FOREIGN KEY (user_id) REFERENCES usuarios(id)"
        ))
    return db_session


@pytest_asyncio.fixture(scope="function")
async def tenant(ensure_tables: AsyncSession) -> "Tenant":
    import uuid
    from app.models.tenant import Tenant
    unique = uuid.uuid4().hex[:8]
    tenant_obj = Tenant(nombre=f"Test University {unique}", slug=f"test-university-{unique}")
    ensure_tables.add(tenant_obj)
    await ensure_tables.commit()
    await ensure_tables.refresh(tenant_obj)
    return tenant_obj


@pytest_asyncio.fixture(scope="function")
async def tenant_context(tenant: "Tenant") -> "Tenant":
    from app.core.tenancy import set_current_tenant_id
    set_current_tenant_id(tenant.id)
    yield tenant
    set_current_tenant_id(None)
