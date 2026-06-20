import uuid
from datetime import datetime, timezone

import pytest
from sqlalchemy import String
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Mapped, mapped_column

from app.core.exceptions import TenantMismatchError
from app.core.tenancy import get_current_tenant_id, set_current_tenant_id
from app.models.mixins import EntityMixin
from app.repositories.base import BaseRepository


class _TestEntity(EntityMixin):
    __tablename__ = "_test_entities"
    label: Mapped[str] = mapped_column(String(100))


@pytest.mark.asyncio
class TestBaseRepositoryGet:
    async def test_get_returns_object_for_correct_tenant(
        self, ensure_tables: AsyncSession, tenant_context: None
    ):
        entity = _TestEntity(label="entity-a", tenant_id=tenant_context.id)
        ensure_tables.add(entity)
        await ensure_tables.commit()
        await ensure_tables.refresh(entity)

        repo = BaseRepository(ensure_tables, _TestEntity)
        found = await repo.get(entity.id)
        assert found is not None
        assert found.label == "entity-a"

    async def test_get_returns_none_for_wrong_tenant(
        self, ensure_tables: AsyncSession, tenant_context: None
    ):
        entity = _TestEntity(label="entity-a", tenant_id=tenant_context.id)
        ensure_tables.add(entity)
        await ensure_tables.commit()
        await ensure_tables.refresh(entity)

        other_tid = uuid.uuid4()
        repo = BaseRepository(ensure_tables, _TestEntity)
        found = await repo.get(entity.id, tenant_id=other_tid)
        assert found is None

    async def test_get_without_tenant_context_raises(
        self, ensure_tables: AsyncSession
    ):
        set_current_tenant_id(None)
        repo = BaseRepository(ensure_tables, _TestEntity)
        with pytest.raises(TenantMismatchError):
            await repo.get(uuid.uuid4())


@pytest.mark.asyncio
class TestBaseRepositoryList:
    async def test_list_returns_only_tenant_objects(
        self, ensure_tables: AsyncSession, tenant_context: None
    ):
        from app.models.tenant import Tenant
        suffix = uuid.uuid4().hex[:8]
        other_tenant = Tenant(nombre=f"Other Tenant {suffix}", slug=f"other-{suffix}")
        ensure_tables.add(other_tenant)
        await ensure_tables.commit()
        await ensure_tables.refresh(other_tenant)

        e1 = _TestEntity(label="e1", tenant_id=tenant_context.id)
        e2 = _TestEntity(label="e2", tenant_id=tenant_context.id)
        e3 = _TestEntity(label="e3", tenant_id=other_tenant.id)
        ensure_tables.add_all([e1, e2, e3])
        await ensure_tables.commit()

        repo = BaseRepository(ensure_tables, _TestEntity)
        results = await repo.list()
        assert len(results) == 2
        assert {r.label for r in results} == {"e1", "e2"}

    async def test_list_excludes_deleted(
        self, ensure_tables: AsyncSession, tenant_context: None
    ):
        e1 = _TestEntity(label="active", tenant_id=tenant_context.id)
        e2 = _TestEntity(label="deleted", tenant_id=tenant_context.id)
        e2.deleted_at = datetime.now(timezone.utc)
        ensure_tables.add_all([e1, e2])
        await ensure_tables.commit()

        repo = BaseRepository(ensure_tables, _TestEntity)
        results = await repo.list()
        assert len(results) == 1
        assert results[0].label == "active"


@pytest.mark.asyncio
class TestBaseRepositoryCreate:
    async def test_create_persists_and_returns(
        self, ensure_tables: AsyncSession, tenant_context: None
    ):
        entity = _TestEntity(label="new-entity", tenant_id=tenant_context.id)
        repo = BaseRepository(ensure_tables, _TestEntity)
        created = await repo.create(entity)
        assert created.id is not None
        assert created.label == "new-entity"
        assert created.created_at is not None
        assert created.updated_at is not None

    async def test_create_uses_context_tenant_id(
        self, ensure_tables: AsyncSession, tenant_context: None
    ):
        entity = _TestEntity(label="context-tenant")
        entity.tenant_id = tenant_context.id
        repo = BaseRepository(ensure_tables, _TestEntity)
        created = await repo.create(entity)
        assert created.tenant_id == tenant_context.id


@pytest.mark.asyncio
class TestBaseRepositoryUpdate:
    async def test_update_modifies_and_refreshes(
        self, ensure_tables: AsyncSession, tenant_context: None
    ):
        entity = _TestEntity(label="original", tenant_id=tenant_context.id)
        ensure_tables.add(entity)
        await ensure_tables.commit()

        repo = BaseRepository(ensure_tables, _TestEntity)
        entity.label = "updated"
        updated = await repo.update(entity)
        assert updated.label == "updated"
        assert updated.id == entity.id

    async def test_update_changes_updated_at(
        self, ensure_tables: AsyncSession, tenant_context: None
    ):
        entity = _TestEntity(label="timestamps", tenant_id=tenant_context.id)
        ensure_tables.add(entity)
        await ensure_tables.commit()
        await ensure_tables.refresh(entity)
        original_updated = entity.updated_at

        repo = BaseRepository(ensure_tables, _TestEntity)
        entity.label = "changed"
        updated = await repo.update(entity)
        assert updated.updated_at >= original_updated


@pytest.mark.asyncio
class TestBaseRepositoryDelete:
    async def test_delete_sets_deleted_at(
        self, ensure_tables: AsyncSession, tenant_context: None
    ):
        entity = _TestEntity(label="to-delete", tenant_id=tenant_context.id)
        ensure_tables.add(entity)
        await ensure_tables.commit()

        repo = BaseRepository(ensure_tables, _TestEntity)
        await repo.delete(entity)
        assert entity.deleted_at is not None

    async def test_get_returns_none_after_delete(
        self, ensure_tables: AsyncSession, tenant_context: None
    ):
        entity = _TestEntity(label="gone", tenant_id=tenant_context.id)
        ensure_tables.add(entity)
        await ensure_tables.commit()
        await ensure_tables.refresh(entity)

        repo = BaseRepository(ensure_tables, _TestEntity)
        await repo.delete(entity)
        await ensure_tables.commit()

        found = await repo.get(entity.id)
        assert found is None
