"""
Seed script — Crea el tenant por defecto, permisos, rol admin, usuario inicial,
y datos demo de carreras y materias.

Uso:
    cd backend
    python -m scripts.seed

Requiere la DB migrada (alembic upgrade head) y las variables de entorno configuradas.
"""

import asyncio
from datetime import date

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.core.database import create_engine, create_session_factory
from app.core.security import hash_password  # argon2
from app.core.tenancy import set_current_tenant_id
from app.models.tenant import Tenant
from app.models.usuario import Usuario
from app.models.role import Rol, Permiso, RolPermiso
from app.models.asignacion import Asignacion
from app.models.carrera import Carrera
from app.models.materia import Materia


# ── Config ────────────────────────────────────────────────────────────────────
DEFAULT_TENANT_NAME = "Universidad Nacional"
DEFAULT_TENANT_SLUG = "universidad-nacional"
ADMIN_EMAIL = "admin@test.com"
ADMIN_PASSWORD = "admin123"


# ── Demo data ────────────────────────────────────────────────────────────────
CARRERAS_DEMO = [
    ("LI", "Licenciatura en Informatica"),
    ("LM", "Licenciatura en Matematicas"),
    ("CP", "Contador Publico"),
    ("AB", "Abogacia"),
    ("ARQ", "Arquitectura"),
]

MATERIAS_DEMO = [
    ("INF101", "Programacion I"),
    ("INF102", "Programacion II"),
    ("INF103", "Estructuras de Datos"),
    ("INF201", "Bases de Datos"),
    ("INF202", "Redes"),
    ("MAT101", "Analisis Matematico I"),
    ("MAT102", "Algebra Lineal"),
    ("MAT201", "Probabilidad y Estadistica"),
    ("CP101", "Contabilidad I"),
    ("CP201", "Contabilidad II"),
]


PERMISOS_SEED = [
    # Estructura academica
    ("estructura:gestionar", "estructura", "gestionar", "Gestionar carreras/materias/cohortes"),
    ("estructura:ver", "estructura", "ver", "Ver carreras/materias/cohortes"),
    # Usuarios
    ("usuarios:gestionar", "usuarios", "gestionar", "Gestionar usuarios"),
    ("usuarios:ver", "usuarios", "ver", "Ver usuarios"),
    # Asignaciones
    ("asignaciones:gestionar", "asignaciones", "gestionar", "Gestionar asignaciones"),
    ("asignaciones:ver", "asignaciones", "ver", "Ver asignaciones"),
    # Padron
    ("padron:importar", "padron", "importar", "Importar padron desde Moodle"),
    ("padron:ver", "padron", "ver", "Ver versiones del padron"),
    ("padron:vaciar", "padron", "vaciar", "Vaciar padron de una materia"),
]


async def seed():
    settings = Settings()
    engine = create_engine(settings.DATABASE_URL)
    session_factory = create_session_factory(engine)

    async with session_factory() as session:
        # ── 1. Verificar si ya existe el tenant ──
        result = await session.execute(
            select(Tenant).where(Tenant.slug == DEFAULT_TENANT_SLUG, Tenant.deleted_at.is_(None))
        )
        existing = result.scalar_one_or_none()
        if existing:
            print(f"[OK] El tenant '{DEFAULT_TENANT_SLUG}' ya existe (id={existing.id}). Omitiendo creacion.")
            tenant = existing
        else:
            tenant = Tenant(nombre=DEFAULT_TENANT_NAME, slug=DEFAULT_TENANT_SLUG)
            session.add(tenant)
            await session.commit()
            await session.refresh(tenant)
            print(f"[OK] Tenant creado: {tenant.nombre} (slug={tenant.slug}, id={tenant.id})")

        set_current_tenant_id(tenant.id)

        # ── 2. Crear permisos (globales, no atados a tenant) ──
        permiso_objects = {}
        for codigo, modulo, accion, nombre in PERMISOS_SEED:
            result = await session.execute(
                select(Permiso).where(Permiso.codigo == codigo)
            )
            p = result.scalar_one_or_none()
            if p:
                permiso_objects[codigo] = p
            else:
                p = Permiso(codigo=codigo, modulo=modulo, accion=accion, nombre=nombre)
                session.add(p)
                permiso_objects[codigo] = p
        await session.commit()
        print(f"[OK] {len(permiso_objects)} permisos sincronizados.")

        # ── 3. Crear rol admin ──
        result = await session.execute(
            select(Rol).where(Rol.tenant_id == tenant.id, Rol.codigo == "admin")
        )
        admin_rol = result.scalar_one_or_none()
        if admin_rol:
            print(f"[OK] Rol 'admin' ya existe (id={admin_rol.id}).")
        else:
            admin_rol = Rol(
                tenant_id=tenant.id,
                codigo="admin",
                nombre="Administrador",
                descripcion="Acceso total a todas las funcionalidades",
            )
            session.add(admin_rol)
            await session.commit()
            await session.refresh(admin_rol)
            print(f"[OK] Rol 'admin' creado (id={admin_rol.id}).")

        # ── 4. Asignar todos los permisos al rol admin ──
        for codigo, p in permiso_objects.items():
            result = await session.execute(
                select(RolPermiso).where(
                    RolPermiso.rol_id == admin_rol.id,
                    RolPermiso.permiso_id == p.id,
                )
            )
            if not result.scalar_one_or_none():
                rp = RolPermiso(rol_id=admin_rol.id, permiso_id=p.id)
                session.add(rp)
        await session.commit()
        print(f"[OK] Permisos asignados al rol 'admin'.")

        # ── 5. Crear usuario admin ──
        result = await session.execute(
            select(Usuario).where(
                Usuario.tenant_id == tenant.id,
                Usuario.email == ADMIN_EMAIL,
                Usuario.deleted_at.is_(None),
            )
        )
        admin_user = result.scalar_one_or_none()
        if admin_user:
            print(f"[OK] Usuario '{ADMIN_EMAIL}' ya existe (id={admin_user.id}).")
        else:
            admin_user = Usuario(
                tenant_id=tenant.id,
                email=ADMIN_EMAIL,
                password_hash=hash_password(ADMIN_PASSWORD),
                nombre="Admin",
                apellido="Sistema",
            )
            session.add(admin_user)
            await session.commit()
            await session.refresh(admin_user)
            print(f"[OK] Usuario '{ADMIN_EMAIL}' creado (id={admin_user.id}).")

        # ── 6. Asignar rol admin al usuario ──
        result = await session.execute(
            select(Asignacion).where(
                Asignacion.usuario_id == admin_user.id,
                Asignacion.rol == "admin",
                Asignacion.deleted_at.is_(None),
            )
        )
        if not result.scalar_one_or_none():
            asignacion = Asignacion(
                tenant_id=tenant.id,
                usuario_id=admin_user.id,
                rol="admin",
                desde=date.today(),
            )
            session.add(asignacion)
            await session.commit()
            print(f"[OK] Rol 'admin' asignado al usuario '{ADMIN_EMAIL}'.")
        else:
            print(f"[OK] El usuario '{ADMIN_EMAIL}' ya tiene el rol 'admin'.")

        # ── 7. Seed carreras demo ──
        carreras_count = 0
        for codigo, nombre in CARRERAS_DEMO:
            result = await session.execute(
                select(Carrera).where(
                    Carrera.tenant_id == tenant.id,
                    Carrera.codigo == codigo,
                    Carrera.deleted_at.is_(None),
                )
            )
            if not result.scalar_one_or_none():
                c = Carrera(tenant_id=tenant.id, codigo=codigo, nombre=nombre)
                session.add(c)
                carreras_count += 1
        await session.commit()
        if carreras_count:
            print(f"[OK] {carreras_count} carreras demo creadas.")
        else:
            print("[OK] Las carreras demo ya existen.")

        # ── 8. Seed materias demo ──
        materias_count = 0
        for codigo, nombre in MATERIAS_DEMO:
            result = await session.execute(
                select(Materia).where(
                    Materia.tenant_id == tenant.id,
                    Materia.codigo == codigo,
                    Materia.deleted_at.is_(None),
                )
            )
            if not result.scalar_one_or_none():
                m = Materia(tenant_id=tenant.id, codigo=codigo, nombre=nombre)
                session.add(m)
                materias_count += 1
        await session.commit()
        if materias_count:
            print(f"[OK] {materias_count} materias demo creadas.")
        else:
            print("[OK] Las materias demo ya existen.")

        print("\n-- Seed completado --")
        print(f"   Institucion: {DEFAULT_TENANT_SLUG}")
        print(f"   Email:       {ADMIN_EMAIL}")
        print(f"   Contrasena:  {ADMIN_PASSWORD}")

    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(seed())
