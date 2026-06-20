"""Create roles, permisos, roles_permisos tables with seed data.

Revision ID: 004
Revises: 003
Create Date: 2026-06-19
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql
from sqlalchemy.sql import text

revision: str = "004"
down_revision: Union[str, None] = "003"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "roles",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            primary_key=True,
            server_default=sa.text("gen_random_uuid()"),
        ),
        sa.Column(
            "tenant_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("tenants.id"),
            nullable=False,
        ),
        sa.Column("codigo", sa.String(50), nullable=False),
        sa.Column("nombre", sa.String(255), nullable=False),
        sa.Column("descripcion", sa.Text, nullable=True),
        sa.UniqueConstraint(
            "tenant_id", "codigo", name="uq_rol_tenant_codigo"
        ),
    )

    op.create_table(
        "permisos",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            primary_key=True,
            server_default=sa.text("gen_random_uuid()"),
        ),
        sa.Column("codigo", sa.String(100), unique=True, nullable=False),
        sa.Column("modulo", sa.String(50), nullable=False),
        sa.Column("accion", sa.String(50), nullable=False),
        sa.Column("nombre", sa.String(255), nullable=False),
        sa.Column(
            "scope_propio",
            sa.Boolean,
            nullable=False,
            server_default=sa.text("false"),
        ),
    )

    op.create_table(
        "roles_permisos",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            primary_key=True,
            server_default=sa.text("gen_random_uuid()"),
        ),
        sa.Column(
            "rol_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("roles.id"),
            nullable=False,
        ),
        sa.Column(
            "permiso_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("permisos.id"),
            nullable=False,
        ),
    )

    _seed_data(op.get_bind())


def _seed_data(conn) -> None:
    tenant_id = _ensure_tenant(conn)
    _seed_roles(conn, tenant_id)
    _seed_permisos(conn)
    _seed_roles_permisos(conn)


def _ensure_tenant(conn) -> str:
    result = conn.execute(text("SELECT id FROM tenants LIMIT 1"))
    row = result.fetchone()
    if row is not None:
        return row[0]

    result = conn.execute(
        text(
            "INSERT INTO tenants (id, nombre, slug, config) "
            "VALUES (gen_random_uuid(), 'Default', 'default', '{}'::jsonb) "
            "RETURNING id"
        )
    )
    return result.fetchone()[0]


ROLES = [
    ("ALUMNO", "Alumno", "Estudiante de la institución"),
    ("TUTOR", "Tutor", "Tutor o responsable del alumno"),
    ("PROFESOR", "Profesor", "Docente a cargo de materias"),
    ("COORDINADOR", "Coordinador", "Coordinador académico"),
    ("NEXO", "Nexo", "Nexo entre institución y empresa"),
    ("ADMIN", "Administrador", "Administrador del sistema"),
    ("FINANZAS", "Finanzas", "Personal de administración financiera"),
]


def _seed_roles(conn, tenant_id: str) -> None:
    for codigo, nombre, descripcion in ROLES:
        conn.execute(
            text(
                "INSERT INTO roles (id, tenant_id, codigo, nombre, descripcion) "
                "VALUES (gen_random_uuid(), :tenant_id, :codigo, :nombre, :descripcion) "
                "ON CONFLICT (tenant_id, codigo) DO NOTHING"
            ),
            {
                "tenant_id": tenant_id,
                "codigo": codigo,
                "nombre": nombre,
                "descripcion": descripcion,
            },
        )


PERMISOS = [
    # (codigo, modulo, accion, nombre, scope_propio)
    ("estado_academico:ver", "estado_academico", "ver", "Ver estado académico", True),
    ("evaluaciones:reservar", "evaluaciones", "reservar", "Reservar evaluaciones", True),
    ("avisos:confirmar", "avisos", "confirmar", "Confirmar avisos", False),
    ("calificaciones:importar", "calificaciones", "importar", "Importar calificaciones", True),
    ("atrasados:ver", "atrasados", "ver", "Ver atrasados", True),
    ("entregas:detectar", "entregas", "detectar", "Detectar entregas", True),
    ("comunicacion:enviar", "comunicacion", "enviar", "Enviar comunicación", True),
    ("comunicacion:aprobar", "comunicacion", "aprobar", "Aprobar comunicación", False),
    ("encuentros:gestionar", "encuentros", "gestionar", "Gestionar encuentros", True),
    ("guardias:registrar", "guardias", "registrar", "Registrar guardias", True),
    ("tareas:gestionar", "tareas", "gestionar", "Gestionar tareas", True),
    ("avisos:publicar", "avisos", "publicar", "Publicar avisos", False),
    ("equipos:asignar", "equipos", "asignar", "Asignar equipos", False),
    ("estructura:gestionar", "estructura", "gestionar", "Gestionar estructura académica", False),
    ("usuarios:gestionar", "usuarios", "gestionar", "Gestionar usuarios", False),
    ("auditoria:ver", "auditoria", "ver", "Ver auditoría", True),
    ("liquidaciones:operar", "liquidaciones", "operar", "Operar liquidaciones", False),
    ("liquidaciones:cerrar", "liquidaciones", "cerrar", "Cerrar liquidaciones", False),
    ("facturas:gestionar", "facturas", "gestionar", "Gestionar facturas", False),
    ("tenant:configurar", "tenant", "configurar", "Configurar tenant", False),
]


def _seed_permisos(conn) -> None:
    for codigo, modulo, accion, nombre, scope_propio in PERMISOS:
        conn.execute(
            text(
                "INSERT INTO permisos (id, codigo, modulo, accion, nombre, scope_propio) "
                "VALUES (gen_random_uuid(), :codigo, :modulo, :accion, :nombre, :scope_propio) "
                "ON CONFLICT (codigo) DO NOTHING"
            ),
            {
                "codigo": codigo,
                "modulo": modulo,
                "accion": accion,
                "nombre": nombre,
                "scope_propio": scope_propio,
            },
        )


# Matrix: {rol_codigo: [permiso_codigo, ...]}
MATRIX = {
    "ALUMNO": [
        "estado_academico:ver",
        "evaluaciones:reservar",
        "avisos:confirmar",
    ],
    "TUTOR": [
        "avisos:confirmar",
        "atrasados:ver",
        "entregas:detectar",
        "encuentros:gestionar",
        "guardias:registrar",
    ],
    "PROFESOR": [
        "avisos:confirmar",
        "calificaciones:importar",
        "atrasados:ver",
        "entregas:detectar",
        "comunicacion:enviar",
        "encuentros:gestionar",
        "guardias:registrar",
        "tareas:gestionar",
    ],
    "COORDINADOR": [
        "avisos:confirmar",
        "calificaciones:importar",
        "atrasados:ver",
        "entregas:detectar",
        "comunicacion:enviar",
        "comunicacion:aprobar",
        "encuentros:gestionar",
        "guardias:registrar",
        "tareas:gestionar",
        "avisos:publicar",
        "equipos:asignar",
        "auditoria:ver",
    ],
    "NEXO": [
        "avisos:confirmar",
    ],
    "ADMIN": [
        "avisos:confirmar",
        "calificaciones:importar",
        "atrasados:ver",
        "entregas:detectar",
        "comunicacion:enviar",
        "comunicacion:aprobar",
        "encuentros:gestionar",
        "guardias:registrar",
        "tareas:gestionar",
        "avisos:publicar",
        "equipos:asignar",
        "estructura:gestionar",
        "usuarios:gestionar",
        "auditoria:ver",
        "tenant:configurar",
    ],
    "FINANZAS": [
        "avisos:confirmar",
        "auditoria:ver",
        "liquidaciones:operar",
        "liquidaciones:cerrar",
        "facturas:gestionar",
    ],
}


def _seed_roles_permisos(conn) -> None:
    for rol_codigo, permisos_codigos in MATRIX.items():
        for permiso_codigo in permisos_codigos:
            conn.execute(
                text(
                    "INSERT INTO roles_permisos (id, rol_id, permiso_id) "
                    "SELECT gen_random_uuid(), r.id, p.id "
                    "FROM roles r, permisos p "
                    "WHERE r.codigo = :rol_codigo AND p.codigo = :permiso_codigo "
                    "ON CONFLICT DO NOTHING"
                ),
                {
                    "rol_codigo": rol_codigo,
                    "permiso_codigo": permiso_codigo,
                },
            )


def downgrade() -> None:
    op.drop_table("roles_permisos")
    op.drop_table("permisos")
    op.drop_table("roles")
