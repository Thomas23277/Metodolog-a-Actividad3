import uuid
from datetime import date

import pytest

from app.core.exceptions import AppException, NotFoundException
from app.core.tenancy import set_current_tenant_id
from app.models.carrera import Carrera
from app.services.cohorte_service import CohorteService


@pytest.fixture
async def carrera(ensure_tables, tenant_context):
    obj = Carrera(
        tenant_id=tenant_context.id,
        codigo="LIC",
        nombre="Licenciatura",
        estado="activa",
    )
    ensure_tables.add(obj)
    await ensure_tables.commit()
    await ensure_tables.refresh(obj)
    return obj


class TestCohorteServiceCreate:
    async def test_creates_cohorte(self, ensure_tables, tenant_context, carrera):
        service = CohorteService(ensure_tables)
        obj = await service.create(
            carrera_id=carrera.id,
            nombre="2024",
            anio=2024,
            vig_desde=date(2024, 3, 1),
        )
        assert obj.id is not None
        assert obj.nombre == "2024"
        assert obj.anio == 2024
        assert obj.estado == "activa"
        assert obj.tenant_id == tenant_context.id

    async def test_carrera_inactiva_raises(self, ensure_tables, tenant_context):
        set_current_tenant_id(tenant_context.id)
        inactiva = Carrera(
            tenant_id=tenant_context.id,
            codigo="INA",
            nombre="Inactiva",
            estado="inactiva",
        )
        ensure_tables.add(inactiva)
        await ensure_tables.commit()
        await ensure_tables.refresh(inactiva)

        service = CohorteService(ensure_tables)
        with pytest.raises(AppException) as excinfo:
            await service.create(
                carrera_id=inactiva.id,
                nombre="2024",
                anio=2024,
                vig_desde=date(2024, 3, 1),
            )
        assert "activa" in str(excinfo.value).lower()

    async def test_duplicate_nombre_raises(self, ensure_tables, tenant_context, carrera):
        service = CohorteService(ensure_tables)
        await service.create(
            carrera_id=carrera.id,
            nombre="2024A",
            anio=2024,
            vig_desde=date(2024, 3, 1),
        )
        with pytest.raises(AppException) as excinfo:
            await service.create(
                carrera_id=carrera.id,
                nombre="2024A",
                anio=2024,
                vig_desde=date(2024, 3, 1),
            )
        assert "ya existe" in str(excinfo.value).lower()

    async def test_same_nombre_different_carrera_ok(
        self, ensure_tables, tenant_context, carrera
    ):
        set_current_tenant_id(tenant_context.id)
        otra = Carrera(
            tenant_id=tenant_context.id,
            codigo="OTR",
            nombre="Otra",
            estado="activa",
        )
        ensure_tables.add(otra)
        await ensure_tables.commit()
        await ensure_tables.refresh(otra)

        service = CohorteService(ensure_tables)
        c1 = await service.create(
            carrera_id=carrera.id,
            nombre="2024",
            anio=2024,
            vig_desde=date(2024, 3, 1),
        )
        c2 = await service.create(
            carrera_id=otra.id,
            nombre="2024",
            anio=2024,
            vig_desde=date(2024, 3, 1),
        )
        assert c1.id != c2.id

    async def test_nonexistent_carrera_raises(self, ensure_tables, tenant_context):
        service = CohorteService(ensure_tables)
        with pytest.raises(NotFoundException):
            await service.create(
                carrera_id=uuid.uuid4(),
                nombre="2024",
                anio=2024,
                vig_desde=date(2024, 3, 1),
            )


class TestCohorteServiceUpdate:
    async def test_updates_fields(self, ensure_tables, tenant_context, carrera):
        service = CohorteService(ensure_tables)
        created = await service.create(
            carrera_id=carrera.id,
            nombre="2024",
            anio=2024,
            vig_desde=date(2024, 3, 1),
        )
        updated = await service.update(created.id, nombre="2025", anio=2025)
        assert updated.nombre == "2025"
        assert updated.anio == 2025


class TestCohorteServiceDelete:
    async def test_soft_delete(self, ensure_tables, tenant_context, carrera):
        service = CohorteService(ensure_tables)
        created = await service.create(
            carrera_id=carrera.id,
            nombre="DEL",
            anio=2024,
            vig_desde=date(2024, 3, 1),
        )
        await service.delete(created.id)
        with pytest.raises(NotFoundException):
            await service.get(created.id)
