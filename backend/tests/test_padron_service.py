import uuid

import pytest

from app.core.exceptions import NotFoundException
from app.core.tenancy import set_current_tenant_id
from app.models.padron import VersionPadron, EntradaPadron
from app.schemas.padron import EntradaPadronInput
from app.services.padron_service import PadronService


@pytest.fixture
async def materia(ensure_tables, tenant_context):
    from app.models.materia import Materia
    obj = Materia(
        tenant_id=tenant_context.id,
        codigo="MATE101",
        nombre="Matemática I",
    )
    ensure_tables.add(obj)
    await ensure_tables.commit()
    await ensure_tables.refresh(obj)
    return obj


@pytest.fixture
async def carrera(ensure_tables, tenant_context):
    from app.models.carrera import Carrera
    obj = Carrera(
        tenant_id=tenant_context.id,
        codigo="ING",
        nombre="Ingeniería",
    )
    ensure_tables.add(obj)
    await ensure_tables.commit()
    await ensure_tables.refresh(obj)
    return obj


@pytest.fixture
async def usuario(ensure_tables, tenant_context):
    from app.models.usuario import Usuario
    obj = Usuario(
        tenant_id=tenant_context.id,
        email="admin@test.com",
        password_hash="hashed",
        nombre="Admin",
    )
    ensure_tables.add(obj)
    await ensure_tables.commit()
    await ensure_tables.refresh(obj)
    return obj


@pytest.fixture
async def cohorte(ensure_tables, tenant_context, carrera):
    from app.models.cohorte import Cohorte
    from datetime import date
    obj = Cohorte(
        tenant_id=tenant_context.id,
        carrera_id=carrera.id,
        nombre="MAR-2026",
        anio=2026,
        vig_desde=date(2026, 3, 1),
    )
    ensure_tables.add(obj)
    await ensure_tables.commit()
    await ensure_tables.refresh(obj)
    return obj


@pytest.fixture
async def otro_tenant(ensure_tables):
    from app.models.tenant import Tenant
    unique = uuid.uuid4().hex[:8]
    tenant = Tenant(nombre=f"Other {unique}", slug=f"other-{unique}")
    ensure_tables.add(tenant)
    await ensure_tables.commit()
    await ensure_tables.refresh(tenant)
    return tenant


def _sample_entradas() -> list[EntradaPadronInput]:
    return [
        EntradaPadronInput(nombre="Juan", apellidos="Pérez", email="juan@test.com", comision="A", regional="CABA"),
        EntradaPadronInput(nombre="María", apellidos="García", email="maria@test.com", comision="B", regional="GBA"),
        EntradaPadronInput(nombre="Carlos", apellidos="López", email="carlos@test.com", comision="A"),
    ]


class TestImportarPadron:
    async def test_creates_version_and_entries(self, ensure_tables, tenant_context, materia, cohorte, usuario):
        service = PadronService(ensure_tables)
        entradas = _sample_entradas()

        version = await service.importar_padron(
            materia_id=materia.id,
            cohorte_id=cohorte.id,
            cargado_por=usuario.id,
            entradas=entradas,
        )

        assert version.id is not None
        assert version.activa is True
        assert version.materia_id == materia.id
        assert version.cohorte_id == cohorte.id

        # Check entries were created
        loaded = await service.get_version(version.id)
        assert len(loaded.entradas) == 3

    async def test_import_deactivates_previous_version(
        self, ensure_tables, tenant_context, materia, cohorte, usuario
    ):
        service = PadronService(ensure_tables)
        entradas = _sample_entradas()

        # First import
        v1 = await service.importar_padron(
            materia_id=materia.id,
            cohorte_id=cohorte.id,
            cargado_por=usuario.id,
            entradas=entradas[:1],
        )
        assert v1.activa is True

        # Second import should deactivate v1
        v2 = await service.importar_padron(
            materia_id=materia.id,
            cohorte_id=cohorte.id,
            cargado_por=usuario.id,
            entradas=entradas,
        )
        assert v2.activa is True

        # Reload v1
        await ensure_tables.refresh(v1)
        assert v1.activa is False

    async def test_list_versiones(self, ensure_tables, tenant_context, materia, cohorte, usuario):
        service = PadronService(ensure_tables)
        entradas = _sample_entradas()

        await service.importar_padron(
            materia_id=materia.id,
            cohorte_id=cohorte.id,
            cargado_por=usuario.id,
            entradas=entradas,
        )

        versiones = await service.list_versiones(
            materia_id=materia.id,
            cohorte_id=cohorte.id,
        )
        assert len(versiones) == 1
        assert versiones[0].total_entradas == 3

    async def test_get_padron_activo(self, ensure_tables, tenant_context, materia, cohorte, usuario):
        service = PadronService(ensure_tables)
        entradas = _sample_entradas()

        v1 = await service.importar_padron(
            materia_id=materia.id,
            cohorte_id=cohorte.id,
            cargado_por=usuario.id,
            entradas=entradas[:1],
        )

        activo = await service.get_padron_activo(
            materia_id=materia.id,
            cohorte_id=cohorte.id,
        )
        assert activo is not None
        assert activo.id == v1.id

    async def test_tenant_isolation(self, ensure_tables, tenant_context, otro_tenant, materia, cohorte, usuario):
        service1 = PadronService(ensure_tables)
        entradas = _sample_entradas()

        set_current_tenant_id(tenant_context.id)
        v1 = await service1.importar_padron(
            materia_id=materia.id,
            cohorte_id=cohorte.id,
            cargado_por=usuario.id,
            entradas=entradas,
        )

        set_current_tenant_id(otro_tenant.id)
        versiones = await service1.list_versiones(
            materia_id=materia.id,
            cohorte_id=cohorte.id,
        )
        assert len(versiones) == 0


class TestVaciarMateria:
    async def test_vaciar_removes_all(self, ensure_tables, tenant_context, materia, cohorte, usuario):
        service = PadronService(ensure_tables)
        entradas = _sample_entradas()

        await service.importar_padron(
            materia_id=materia.id,
            cohorte_id=cohorte.id,
            cargado_por=usuario.id,
            entradas=entradas,
        )

        count = await service.vaciar_materia(materia.id)
        assert count > 0

        # After vaciar, padron activo should be None
        activo = await service.get_padron_activo(
            materia_id=materia.id,
            cohorte_id=cohorte.id,
        )
        assert activo is None


class TestGetVersion:
    async def test_get_nonexistent_raises(self, ensure_tables, tenant_context):
        service = PadronService(ensure_tables)
        with pytest.raises(NotFoundException):
            await service.get_version(uuid.uuid4())
