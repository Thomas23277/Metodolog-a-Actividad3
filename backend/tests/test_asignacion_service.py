import uuid
from datetime import date

import pytest

from app.core.exceptions import AppException, NotFoundException
from app.core.tenancy import set_current_tenant_id
from app.models.asignacion import Asignacion
from app.models.carrera import Carrera
from app.models.cohorte import Cohorte
from app.models.materia import Materia
from app.models.usuario import Usuario
from app.services.asignacion_service import AsignacionService


@pytest.fixture
async def usuario(ensure_tables, tenant):
    set_current_tenant_id(tenant.id)
    obj = Usuario(
        tenant_id=tenant.id,
        email="asig@test.com",
        password_hash="hash",
    )
    ensure_tables.add(obj)
    await ensure_tables.commit()
    await ensure_tables.refresh(obj)
    return obj


@pytest.fixture
async def carrera_activa(ensure_tables, tenant):
    set_current_tenant_id(tenant.id)
    obj = Carrera(
        tenant_id=tenant.id,
        codigo="TEST-CARRERA",
        nombre="Test Carrera",
        estado="activa",
    )
    ensure_tables.add(obj)
    await ensure_tables.commit()
    await ensure_tables.refresh(obj)
    return obj


@pytest.fixture
async def carrera_inactiva(ensure_tables, tenant):
    set_current_tenant_id(tenant.id)
    obj = Carrera(
        tenant_id=tenant.id,
        codigo="TEST-CARRERA-INACT",
        nombre="Test Carrera Inactiva",
        estado="inactiva",
    )
    ensure_tables.add(obj)
    await ensure_tables.commit()
    await ensure_tables.refresh(obj)
    return obj


@pytest.fixture
async def materia(ensure_tables, tenant):
    set_current_tenant_id(tenant.id)
    obj = Materia(
        tenant_id=tenant.id,
        codigo="TEST-MAT",
        nombre="Test Materia",
    )
    ensure_tables.add(obj)
    await ensure_tables.commit()
    await ensure_tables.refresh(obj)
    return obj


@pytest.fixture
async def cohorte(ensure_tables, tenant, carrera_activa):
    set_current_tenant_id(tenant.id)
    obj = Cohorte(
        tenant_id=tenant.id,
        carrera_id=carrera_activa.id,
        nombre="2024",
        anio=2024,
        vig_desde=date(2024, 1, 1),
    )
    ensure_tables.add(obj)
    await ensure_tables.commit()
    await ensure_tables.refresh(obj)
    return obj


class TestAsignacionServiceCreate:
    async def test_create_with_minimal_fields(
        self, ensure_tables, tenant, usuario
    ):
        set_current_tenant_id(tenant.id)
        svc = AsignacionService(ensure_tables)
        obj = await svc.create(
            usuario_id=usuario.id,
            rol="PROFESOR",
            desde=date(2024, 1, 1),
        )
        assert obj.id is not None
        assert obj.rol == "PROFESOR"
        assert obj.desde == date(2024, 1, 1)
        assert obj.hasta is None

    async def test_create_with_all_fields(
        self, ensure_tables, tenant, usuario, carrera_activa, materia, cohorte
    ):
        set_current_tenant_id(tenant.id)
        svc = AsignacionService(ensure_tables)
        obj = await svc.create(
            usuario_id=usuario.id,
            rol="COORDINADOR",
            materia_id=materia.id,
            carrera_id=carrera_activa.id,
            cohorte_id=cohorte.id,
            comisiones=["A", "B"],
            responsable_id=usuario.id,
            desde=date(2024, 1, 1),
            hasta=date(2024, 12, 31),
        )
        assert obj.materia_id == materia.id
        assert obj.carrera_id == carrera_activa.id
        assert obj.cohorte_id == cohorte.id
        assert obj.comisiones == ["A", "B"]
        assert obj.responsable_id == usuario.id

    async def test_create_with_inactive_carrera_raises(
        self, ensure_tables, tenant, usuario, carrera_inactiva
    ):
        set_current_tenant_id(tenant.id)
        svc = AsignacionService(ensure_tables)
        with pytest.raises(AppException) as exc:
            await svc.create(
                usuario_id=usuario.id,
                rol="PROFESOR",
                carrera_id=carrera_inactiva.id,
                desde=date(2024, 1, 1),
            )
        assert "no está activa" in str(exc.value.message).lower()

    async def test_create_nonexistent_usuario_raises(
        self, ensure_tables, tenant
    ):
        set_current_tenant_id(tenant.id)
        svc = AsignacionService(ensure_tables)
        with pytest.raises(NotFoundException):
            await svc.create(
                usuario_id=uuid.uuid4(),
                rol="PROFESOR",
                desde=date(2024, 1, 1),
            )


class TestAsignacionServiceActive:
    async def test_is_active_without_end_date(
        self, ensure_tables, tenant, usuario
    ):
        set_current_tenant_id(tenant.id)
        svc = AsignacionService(ensure_tables)
        obj = await svc.create(
            usuario_id=usuario.id,
            rol="PROFESOR",
            desde=date(2024, 1, 1),
        )
        assert await svc.is_active(obj.id) is True

    async def test_is_active_with_future_end_date(
        self, ensure_tables, tenant, usuario
    ):
        set_current_tenant_id(tenant.id)
        svc = AsignacionService(ensure_tables)
        obj = await svc.create(
            usuario_id=usuario.id,
            rol="PROFESOR",
            desde=date(2024, 1, 1),
            hasta=date(2099, 12, 31),
        )
        assert await svc.is_active(obj.id) is True

    async def test_is_active_with_past_end_date(
        self, ensure_tables, tenant, usuario
    ):
        set_current_tenant_id(tenant.id)
        svc = AsignacionService(ensure_tables)
        obj = await svc.create(
            usuario_id=usuario.id,
            rol="PROFESOR",
            desde=date(2020, 1, 1),
            hasta=date(2020, 12, 31),
        )
        assert await svc.is_active(obj.id) is False


class TestAsignacionServiceGet:
    async def test_get_returns_asignacion(
        self, ensure_tables, tenant, usuario
    ):
        set_current_tenant_id(tenant.id)
        svc = AsignacionService(ensure_tables)
        obj = await svc.create(
            usuario_id=usuario.id,
            rol="PROFESOR",
            desde=date(2024, 1, 1),
        )
        fetched = await svc.get(obj.id)
        assert fetched.id == obj.id
        assert fetched.rol == "PROFESOR"


class TestAsignacionServiceUpdate:
    async def test_update_changes_fields(
        self, ensure_tables, tenant, usuario
    ):
        set_current_tenant_id(tenant.id)
        svc = AsignacionService(ensure_tables)
        obj = await svc.create(
            usuario_id=usuario.id,
            rol="PROFESOR",
            desde=date(2024, 1, 1),
        )
        updated = await svc.update(obj.id, rol="COORDINADOR")
        assert updated.rol == "COORDINADOR"


class TestAsignacionServiceList:
    async def test_list_returns_all(
        self, ensure_tables, tenant, usuario
    ):
        set_current_tenant_id(tenant.id)
        svc = AsignacionService(ensure_tables)
        await svc.create(
            usuario_id=usuario.id,
            rol="PROFESOR",
            desde=date(2024, 1, 1),
        )
        results = await svc.list()
        assert len(results) >= 1


class TestAsignacionServiceDelete:
    async def test_delete_soft_deletes(
        self, ensure_tables, tenant, usuario
    ):
        set_current_tenant_id(tenant.id)
        svc = AsignacionService(ensure_tables)
        obj = await svc.create(
            usuario_id=usuario.id,
            rol="PROFESOR",
            desde=date(2024, 1, 1),
        )
        await svc.delete(obj.id)
        assert obj.deleted_at is not None

    async def test_get_deleted_raises(
        self, ensure_tables, tenant, usuario
    ):
        set_current_tenant_id(tenant.id)
        svc = AsignacionService(ensure_tables)
        obj = await svc.create(
            usuario_id=usuario.id,
            rol="PROFESOR",
            desde=date(2024, 1, 1),
        )
        await svc.delete(obj.id)
        with pytest.raises(NotFoundException):
            await svc.get(obj.id)
