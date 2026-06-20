import uuid

import pytest
import pytest_asyncio
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.tenant import SLUG_PATTERN, Tenant


class TestTenantSlugGeneration:
    def test_generate_slug_simple(self):
        assert Tenant._generate_slug("Test University") == "test-university"

    def test_generate_slug_unicode(self):
        slug = Tenant._generate_slug("Universidad Nacional de Luján")
        assert slug == "universidad-nacional-de-lujan"

    def test_generate_slug_special_chars(self):
        slug = Tenant._generate_slug("Universidad@#$% Nacional!!!")
        assert slug == "universidad-nacional"

    def test_generate_slug_multiple_spaces(self):
        slug = Tenant._generate_slug("Universidad    Nacional")
        assert slug == "universidad-nacional"

    def test_generate_slug_leading_trailing_spaces(self):
        slug = Tenant._generate_slug("  Universidad Nacional  ")
        assert slug == "universidad-nacional"

    def test_generate_slug_empty_string(self):
        assert Tenant._generate_slug("") == ""


class TestTenantSlugValidation:
    def test_valid_slug_accepted(self):
        tenant = Tenant(nombre="Test", slug="my-university")
        assert tenant.slug == "my-university"

    def test_invalid_slug_raises(self):
        with pytest.raises(ValueError, match="Invalid slug format"):
            Tenant(nombre="Test", slug="Invalid Slug!!!")

    def test_slug_pattern_matches_valid(self):
        assert SLUG_PATTERN.match("test")
        assert SLUG_PATTERN.match("test-university")
        assert SLUG_PATTERN.match("a123")
        assert SLUG_PATTERN.match("a" * 255)

    def test_slug_pattern_rejects_invalid(self):
        assert not SLUG_PATTERN.match("-test")
        assert not SLUG_PATTERN.match("test-")
        assert not SLUG_PATTERN.match("Test")
        assert not SLUG_PATTERN.match("test university")
        assert not SLUG_PATTERN.match("test@university")
        assert not SLUG_PATTERN.match("")


class TestTenantModelDB:
    @pytest.mark.asyncio
    async def test_create_tenant_with_auto_slug(self, ensure_tables: AsyncSession):
        suffix = uuid.uuid4().hex[:8]
        tenant = Tenant(nombre=f"Test University {suffix}")
        ensure_tables.add(tenant)
        await ensure_tables.commit()
        await ensure_tables.refresh(tenant)
        assert tenant.id is not None
        assert tenant.slug == f"test-university-{suffix}"
        assert tenant.created_at is not None
        assert tenant.updated_at is not None
        assert tenant.deleted_at is None
        assert tenant.config == {}

    @pytest.mark.asyncio
    async def test_create_tenant_with_manual_slug(self, ensure_tables: AsyncSession):
        suffix = uuid.uuid4().hex[:8]
        tenant = Tenant(nombre=f"Other {suffix}", slug=f"custom-{suffix}")
        ensure_tables.add(tenant)
        await ensure_tables.commit()
        await ensure_tables.refresh(tenant)
        assert tenant.slug == f"custom-{suffix}"

    @pytest.mark.asyncio
    async def test_slug_uniqueness_enforced(self, ensure_tables: AsyncSession):
        suffix = uuid.uuid4().hex[:8]
        slug = f"unique-{suffix}"
        tenant1 = Tenant(nombre=f"First {suffix}", slug=slug)
        ensure_tables.add(tenant1)
        await ensure_tables.commit()

        tenant2 = Tenant(nombre=f"Second {suffix}", slug=slug)
        ensure_tables.add(tenant2)
        with pytest.raises(Exception):
            await ensure_tables.commit()
        await ensure_tables.rollback()

    @pytest.mark.asyncio
    async def test_tenant_timestamps_update(self, ensure_tables: AsyncSession):
        suffix = uuid.uuid4().hex[:8]
        tenant = Tenant(nombre=f"Timestamps Test {suffix}")
        ensure_tables.add(tenant)
        await ensure_tables.commit()
        await ensure_tables.refresh(tenant)
        original_updated = tenant.updated_at

        tenant.nombre = f"Updated Name {suffix}"
        await ensure_tables.commit()
        await ensure_tables.refresh(tenant)
        assert tenant.updated_at > original_updated

    @pytest.mark.asyncio
    async def test_soft_delete(self, ensure_tables: AsyncSession):
        suffix = uuid.uuid4().hex[:8]
        tenant = Tenant(nombre=f"To Delete {suffix}")
        ensure_tables.add(tenant)
        await ensure_tables.commit()
        await ensure_tables.refresh(tenant)
        assert tenant.deleted_at is None

        from datetime import datetime, timezone
        tenant.deleted_at = datetime.now(timezone.utc)
        await ensure_tables.commit()

        result = await ensure_tables.execute(
            text("SELECT deleted_at FROM tenants WHERE id = :id"),
            {"id": tenant.id},
        )
        row = result.fetchone()
        assert row is not None
        assert row[0] is not None
