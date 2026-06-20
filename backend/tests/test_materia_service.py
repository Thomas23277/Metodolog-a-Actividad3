import uuid

import pytest

from app.core.exceptions import AppException, NotFoundException
from app.core.tenancy import set_current_tenant_id
from app.models.tenant import Tenant
from app.services.materia_service import MateriaService


class TestMateriaServiceCreate:
    async def test_creates_materia(self, ensure_tables, tenant_context):
        service = MateriaService(ensure_tables)
        obj = await service.create(codigo="MAT01", nombre="Matemática I")
        assert obj.id is not None
        assert obj.codigo == "MAT01"
        assert obj.nombre == "Matemática I"
        assert obj.estado == "activa"
        assert obj.tenant_id == tenant_context.id

    async def test_duplicate_codigo_raises(self, ensure_tables, tenant_context):
        service = MateriaService(ensure_tables)
        await service.create(codigo="FIS", nombre="Física")
        with pytest.raises(AppException) as excinfo:
            await service.create(codigo="FIS", nombre="Física II")
        assert "código ya existe" in str(excinfo.value).lower()

    async def test_same_codigo_different_tenant_ok(self, ensure_tables, tenant_context):
        other = Tenant(nombre=f"Other {uuid.uuid4().hex[:8]}")
        ensure_tables.add(other)
        await ensure_tables.commit()
        await ensure_tables.refresh(other)

        set_current_tenant_id(tenant_context.id)
        service = MateriaService(ensure_tables)
        await service.create(codigo="MAT01", nombre="Original")

        set_current_tenant_id(other.id)
        obj = await service.create(codigo="MAT01", nombre="Otra sede")
        assert obj.codigo == "MAT01"
        assert obj.tenant_id == other.id


class TestMateriaServiceGet:
    async def test_get_existing(self, ensure_tables, tenant_context):
        service = MateriaService(ensure_tables)
        created = await service.create(codigo="MEC", nombre="Mecánica")
        fetched = await service.get(created.id)
        assert fetched.id == created.id

    async def test_get_nonexistent_raises(self, ensure_tables, tenant_context):
        service = MateriaService(ensure_tables)
        with pytest.raises(NotFoundException):
            await service.get(uuid.uuid4())


class TestMateriaServiceList:
    async def test_list_returns_all(self, ensure_tables, tenant_context):
        service = MateriaService(ensure_tables)
        await service.create(codigo="A", nombre="Alpha")
        await service.create(codigo="B", nombre="Beta")
        results = await service.list()
        assert len(results) == 2


class TestMateriaServiceUpdate:
    async def test_updates_fields(self, ensure_tables, tenant_context):
        service = MateriaService(ensure_tables)
        created = await service.create(codigo="OLD", nombre="Viejo")
        updated = await service.update(created.id, nombre="Nuevo", estado="inactiva")
        assert updated.nombre == "Nuevo"
        assert updated.estado == "inactiva"

    async def test_update_duplicate_codigo_raises(self, ensure_tables, tenant_context):
        service = MateriaService(ensure_tables)
        await service.create(codigo="A", nombre="Alpha")
        b = await service.create(codigo="B", nombre="Beta")
        with pytest.raises(AppException):
            await service.update(b.id, codigo="A")


class TestMateriaServiceDelete:
    async def test_soft_delete(self, ensure_tables, tenant_context):
        service = MateriaService(ensure_tables)
        created = await service.create(codigo="DEL", nombre="Borrar")
        await service.delete(created.id)
        with pytest.raises(NotFoundException):
            await service.get(created.id)
