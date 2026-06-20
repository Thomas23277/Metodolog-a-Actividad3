import uuid

import pytest

from app.core.exceptions import AppException, NotFoundException
from app.core.tenancy import set_current_tenant_id
from app.models.carrera import Carrera
from app.services.carrera_service import CarreraService


class TestCarreraServiceCreate:
    async def test_creates_carrera(self, ensure_tables, tenant_context):
        service = CarreraService(ensure_tables)
        obj = await service.create(codigo="CS01", nombre="Ciencia de la Computación")
        assert obj.id is not None
        assert obj.codigo == "CS01"
        assert obj.nombre == "Ciencia de la Computación"
        assert obj.estado == "activa"
        assert obj.tenant_id == tenant_context.id

    async def test_duplicate_codigo_raises(self, ensure_tables, tenant_context):
        service = CarreraService(ensure_tables)
        await service.create(codigo="CS01", nombre="Ciencia")
        with pytest.raises(AppException) as excinfo:
            await service.create(codigo="CS01", nombre="Otra")
        assert "código ya existe" in str(excinfo.value).lower()

    async def test_same_codigo_different_tenant_ok(self, ensure_tables, tenant_context):
        from app.models.tenant import Tenant

        other = Tenant(nombre=f"Other {uuid.uuid4().hex[:8]}")
        ensure_tables.add(other)
        await ensure_tables.commit()
        await ensure_tables.refresh(other)

        set_current_tenant_id(tenant_context.id)
        service = CarreraService(ensure_tables)
        await service.create(codigo="CS01", nombre="Original")

        set_current_tenant_id(other.id)
        obj = await service.create(codigo="CS01", nombre="Otra sede")
        assert obj.codigo == "CS01"
        assert obj.tenant_id == other.id


class TestCarreraServiceGet:
    async def test_get_existing(self, ensure_tables, tenant_context):
        service = CarreraService(ensure_tables)
        created = await service.create(codigo="MEC", nombre="Mecánica")
        fetched = await service.get(created.id)
        assert fetched.id == created.id
        assert fetched.nombre == "Mecánica"

    async def test_get_nonexistent_raises(self, ensure_tables, tenant_context):
        service = CarreraService(ensure_tables)
        with pytest.raises(NotFoundException):
            await service.get(uuid.uuid4())


class TestCarreraServiceList:
    async def test_list_returns_all(self, ensure_tables, tenant_context):
        service = CarreraService(ensure_tables)
        await service.create(codigo="A", nombre="Alpha")
        await service.create(codigo="B", nombre="Beta")
        results = await service.list()
        assert len(results) == 2


class TestCarreraServiceUpdate:
    async def test_updates_fields(self, ensure_tables, tenant_context):
        service = CarreraService(ensure_tables)
        created = await service.create(codigo="OLD", nombre="Viejo")
        updated = await service.update(created.id, nombre="Nuevo", estado="inactiva")
        assert updated.nombre == "Nuevo"
        assert updated.estado == "inactiva"

    async def test_update_duplicate_codigo_raises(self, ensure_tables, tenant_context):
        service = CarreraService(ensure_tables)
        await service.create(codigo="A", nombre="Alpha")
        b = await service.create(codigo="B", nombre="Beta")
        with pytest.raises(AppException) as excinfo:
            await service.update(b.id, codigo="A")
        assert "código ya existe" in str(excinfo.value).lower()

    async def test_update_same_codigo_no_error(self, ensure_tables, tenant_context):
        service = CarreraService(ensure_tables)
        created = await service.create(codigo="SAME", nombre="Original")
        updated = await service.update(created.id, codigo="SAME", nombre="Updated")
        assert updated.nombre == "Updated"


class TestCarreraServiceDelete:
    async def test_soft_delete(self, ensure_tables, tenant_context):
        service = CarreraService(ensure_tables)
        created = await service.create(codigo="DEL", nombre="Borrar")
        await service.delete(created.id)
        with pytest.raises(NotFoundException):
            await service.get(created.id)
