import uuid

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import async_sessionmaker, AsyncSession

from app.core.dependencies import set_session_factory
from app.core.security import hash_password
from app.core.tenancy import set_current_tenant_id
from app.models.role import Permiso, Rol, RolPermiso
from app.models.asignacion import Asignacion
from app.models.usuario import Usuario


@pytest.fixture(autouse=True)
async def setup_tables(ensure_tables):
    return ensure_tables


@pytest.fixture(autouse=True)
async def override_session_factory(db_session):
    factory = async_sessionmaker(
        db_session.bind, class_=AsyncSession, expire_on_commit=False
    )
    set_session_factory(factory)
    yield
    set_session_factory(None)


@pytest.fixture
async def admin_tenant(ensure_tables):
    from app.models.tenant import Tenant
    unique = uuid.uuid4().hex[:8]
    tenant = Tenant(
        nombre=f"Admin Test {unique}",
        slug=f"admin-test-{unique}",
    )
    ensure_tables.add(tenant)
    await ensure_tables.commit()
    await ensure_tables.refresh(tenant)
    return tenant


@pytest.fixture
async def admin_user(ensure_tables, admin_tenant):
    set_current_tenant_id(admin_tenant.id)
    user = Usuario(
        tenant_id=admin_tenant.id,
        email="admin@test.com",
        password_hash=hash_password("admin-pass"),
        nombre="Admin",
        apellido="Test",
    )
    ensure_tables.add(user)
    await ensure_tables.flush()

    from app.services.permission_service import PermissionService

    rol = Rol(
        tenant_id=admin_tenant.id,
        codigo="ADMIN",
        nombre="Administrador",
    )
    ensure_tables.add(rol)
    await ensure_tables.flush()

    # Look up existing permission from seed data instead of creating it
    from sqlalchemy import select
    stmt = select(Permiso).where(Permiso.codigo == "estructura:gestionar")
    result = await ensure_tables.execute(stmt)
    permiso = result.scalar_one_or_none()
    if permiso is None:
        permiso = Permiso(
            codigo="estructura:gestionar",
            modulo="estructura",
            accion="gestionar",
            nombre="Gestionar estructura académica",
        )
        ensure_tables.add(permiso)
        await ensure_tables.flush()

    ensure_tables.add(RolPermiso(rol_id=rol.id, permiso_id=permiso.id))

    from datetime import date
    asignacion = Asignacion(
        tenant_id=admin_tenant.id,
        usuario_id=user.id,
        rol=rol.codigo,
        desde=date(2024, 1, 1),
    )
    ensure_tables.add(asignacion)
    await ensure_tables.commit()
    await ensure_tables.refresh(user)
    return user


@pytest.fixture
async def auth_headers(admin_tenant, admin_user, async_client):
    from app.core.dependencies import get_db, set_session_factory
    from app.core.config import Settings
    from app.core.security import create_access_token
    settings = Settings()
    token = create_access_token(
        data={
            "sub": str(admin_user.id),
            "tenant_id": str(admin_tenant.id),
            "roles": ["ADMIN"],
        },
        secret=settings.SECRET_KEY,
    )
    return {
        "Authorization": f"Bearer {token}",
        "X-Tenant-ID": str(admin_tenant.id),
    }


class TestCarrerasEndpoints:
    async def test_create_carrera(
        self, async_client: AsyncClient, auth_headers: dict
    ):
        resp = await async_client.post(
            "/api/v1/admin/carreras/",
            json={"codigo": "CS", "nombre": "Computer Science"},
            headers=auth_headers,
        )
        assert resp.status_code == 201
        body = resp.json()
        assert body["codigo"] == "CS"
        assert body["nombre"] == "Computer Science"
        assert body["estado"] == "activa"
        assert "id" in body

    async def test_list_carreras(
        self, async_client: AsyncClient, auth_headers: dict
    ):
        await async_client.post(
            "/api/v1/admin/carreras/",
            json={"codigo": "MEC", "nombre": "Mecánica"},
            headers=auth_headers,
        )
        resp = await async_client.get(
            "/api/v1/admin/carreras/", headers=auth_headers
        )
        assert resp.status_code == 200
        body = resp.json()
        assert len(body) == 1
        assert body[0]["codigo"] == "MEC"

    async def test_get_carrera(
        self, async_client: AsyncClient, auth_headers: dict
    ):
        create_resp = await async_client.post(
            "/api/v1/admin/carreras/",
            json={"codigo": "IND", "nombre": "Industrial"},
            headers=auth_headers,
        )
        created = create_resp.json()
        resp = await async_client.get(
            f"/api/v1/admin/carreras/{created['id']}",
            headers=auth_headers,
        )
        assert resp.status_code == 200
        assert resp.json()["nombre"] == "Industrial"

    async def test_update_carrera(
        self, async_client: AsyncClient, auth_headers: dict
    ):
        create_resp = await async_client.post(
            "/api/v1/admin/carreras/",
            json={"codigo": "OLD", "nombre": "Viejo"},
            headers=auth_headers,
        )
        cid = create_resp.json()["id"]
        resp = await async_client.put(
            f"/api/v1/admin/carreras/{cid}",
            json={"nombre": "Nuevo", "estado": "inactiva"},
            headers=auth_headers,
        )
        assert resp.status_code == 200
        assert resp.json()["nombre"] == "Nuevo"
        assert resp.json()["estado"] == "inactiva"

    async def test_delete_carrera(
        self, async_client: AsyncClient, auth_headers: dict
    ):
        create_resp = await async_client.post(
            "/api/v1/admin/carreras/",
            json={"codigo": "DEL", "nombre": "Borrar"},
            headers=auth_headers,
        )
        cid = create_resp.json()["id"]
        resp = await async_client.delete(
            f"/api/v1/admin/carreras/{cid}",
            headers=auth_headers,
        )
        assert resp.status_code == 204

    async def test_duplicate_codigo_returns_400(
        self, async_client: AsyncClient, auth_headers: dict
    ):
        await async_client.post(
            "/api/v1/admin/carreras/",
            json={"codigo": "DUP", "nombre": "Original"},
            headers=auth_headers,
        )
        resp = await async_client.post(
            "/api/v1/admin/carreras/",
            json={"codigo": "DUP", "nombre": "Duplicado"},
            headers=auth_headers,
        )
        assert resp.status_code == 400

    async def test_missing_permission_returns_403(
        self, async_client: AsyncClient, ensure_tables, admin_tenant
    ):
        from app.core.config import Settings
        from app.core.security import create_access_token, hash_password
        from app.models.usuario import Usuario
        from app.core.tenancy import set_current_tenant_id

        set_current_tenant_id(admin_tenant.id)
        user_no_perm = Usuario(
            tenant_id=admin_tenant.id,
            email="noperm@test.com",
            password_hash=hash_password("pass"),
            nombre="No",
            apellido="Perm",
        )
        ensure_tables.add(user_no_perm)
        await ensure_tables.commit()

        settings = Settings()
        token = create_access_token(
            data={
                "sub": str(user_no_perm.id),
                "tenant_id": str(admin_tenant.id),
                "roles": [],
            },
            secret=settings.SECRET_KEY,
        )
        headers = {
            "Authorization": f"Bearer {token}",
            "X-Tenant-ID": str(admin_tenant.id),
        }
        resp = await async_client.get(
            "/api/v1/admin/carreras/", headers=headers
        )
        assert resp.status_code == 403


class TestMateriasEndpoints:
    async def test_create_materia(
        self, async_client: AsyncClient, auth_headers: dict
    ):
        resp = await async_client.post(
            "/api/v1/admin/materias/",
            json={"codigo": "MAT", "nombre": "Matemáticas"},
            headers=auth_headers,
        )
        assert resp.status_code == 201
        assert resp.json()["codigo"] == "MAT"

    async def test_get_materia(
        self, async_client: AsyncClient, auth_headers: dict
    ):
        create_resp = await async_client.post(
            "/api/v1/admin/materias/",
            json={"codigo": "FIS", "nombre": "Física"},
            headers=auth_headers,
        )
        cid = create_resp.json()["id"]
        resp = await async_client.get(
            f"/api/v1/admin/materias/{cid}",
            headers=auth_headers,
        )
        assert resp.status_code == 200

    async def test_delete_materia(
        self, async_client: AsyncClient, auth_headers: dict
    ):
        create_resp = await async_client.post(
            "/api/v1/admin/materias/",
            json={"codigo": "DEL", "nombre": "Borrar"},
            headers=auth_headers,
        )
        cid = create_resp.json()["id"]
        resp = await async_client.delete(
            f"/api/v1/admin/materias/{cid}",
            headers=auth_headers,
        )
        assert resp.status_code == 204


class TestCohortesEndpoints:
    async def test_create_cohorte(
        self, async_client: AsyncClient, auth_headers: dict
    ):
        carrera_resp = await async_client.post(
            "/api/v1/admin/carreras/",
            json={"codigo": "LIC", "nombre": "Licenciatura"},
            headers=auth_headers,
        )
        carrera_id = carrera_resp.json()["id"]

        resp = await async_client.post(
            "/api/v1/admin/cohortes/",
            json={
                "carrera_id": carrera_id,
                "nombre": "2024",
                "anio": 2024,
                "vig_desde": "2024-03-01",
            },
            headers=auth_headers,
        )
        assert resp.status_code == 201
        body = resp.json()
        assert body["nombre"] == "2024"
        assert body["anio"] == 2024
        assert body["vig_desde"] == "2024-03-01"

    async def test_create_cohorte_con_carrera_inactiva_returns_400(
        self, async_client: AsyncClient, auth_headers: dict
    ):
        carrera_resp = await async_client.post(
            "/api/v1/admin/carreras/",
            json={"codigo": "INA", "nombre": "Inactiva", "estado": "inactiva"},
            headers=auth_headers,
        )
        carrera_id = carrera_resp.json()["id"]

        resp = await async_client.post(
            "/api/v1/admin/cohortes/",
            json={
                "carrera_id": carrera_id,
                "nombre": "2024",
                "anio": 2024,
                "vig_desde": "2024-03-01",
            },
            headers=auth_headers,
        )
        assert resp.status_code == 400

    async def test_list_cohortes(
        self, async_client: AsyncClient, auth_headers: dict
    ):
        carrera_resp = await async_client.post(
            "/api/v1/admin/carreras/",
            json={"codigo": "LIC2", "nombre": "Licenciatura II"},
            headers=auth_headers,
        )
        carrera_id = carrera_resp.json()["id"]

        await async_client.post(
            "/api/v1/admin/cohortes/",
            json={
                "carrera_id": carrera_id,
                "nombre": "2024",
                "anio": 2024,
                "vig_desde": "2024-03-01",
            },
            headers=auth_headers,
        )
        resp = await async_client.get(
            "/api/v1/admin/cohortes/", headers=auth_headers
        )
        assert resp.status_code == 200
        assert len(resp.json()) == 1
