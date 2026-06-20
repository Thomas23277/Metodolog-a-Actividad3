"""usuarios, asignaciones — reemplaza users, añade asignaciones

Revision ID: 005
Revises: 291719ccb032
Create Date: 2026-06-19

- CREATE TABLE usuarios
- INSERT data from users INTO usuarios
- Drop old FK session_tokens.user_id → users.id
- Add new FK session_tokens.user_id → usuarios.id
- DROP TABLE users
- CREATE TABLE asignaciones
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "005"
down_revision: Union[str, None] = "291719ccb032"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. CREATE TABLE usuarios
    op.create_table(
        "usuarios",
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
        sa.Column("email", sa.String(255), nullable=False, index=True),
        sa.Column("password_hash", sa.String(255), nullable=False),
        sa.Column("totp_secret", sa.String(512), nullable=True),
        sa.Column("totp_enabled", sa.Boolean(), nullable=False, server_default="false"),
        sa.Column("nombre", sa.String(255), nullable=True),
        sa.Column("apellido", sa.String(255), nullable=True),
        sa.Column("reset_token_hash", sa.String(64), nullable=True),
        sa.Column("reset_token_expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("dni", sa.String(512), nullable=True),
        sa.Column("cuil", sa.String(512), nullable=True),
        sa.Column("cbu", sa.String(512), nullable=True),
        sa.Column("alias_cbu", sa.String(512), nullable=True),
        sa.Column("banco", sa.String(255), nullable=True),
        sa.Column("regional", sa.String(255), nullable=True),
        sa.Column("legajo", sa.String(50), nullable=True),
        sa.Column("legajo_profesional", sa.String(50), nullable=True),
        sa.Column("facturador", sa.Boolean(), nullable=False, server_default="false"),
        sa.Column("estado", sa.String(20), nullable=False, server_default="activo"),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.UniqueConstraint(
            "tenant_id", "email", name="uq_usuario_tenant_email"
        ),
    )

    # 2. Data migration: copy all existing users into usuarios
    op.execute("""
        INSERT INTO usuarios (
            id, tenant_id, email, password_hash, totp_secret, totp_enabled,
            nombre, apellido, reset_token_hash, reset_token_expires_at,
            created_at, updated_at, deleted_at
        )
        SELECT
            id, tenant_id, email, password_hash, totp_secret, totp_enabled,
            nombre, apellido, reset_token_hash, reset_token_expires_at,
            created_at, updated_at, deleted_at
        FROM users
    """)

    # 3. Drop old FK on session_tokens
    op.drop_constraint(
        "session_tokens_user_id_fkey",
        "session_tokens",
        type_="foreignkey",
    )

    # 4. Create new FK on session_tokens → usuarios.id
    op.create_foreign_key(
        "session_tokens_user_id_fkey",
        "session_tokens",
        "usuarios",
        ["user_id"],
        ["id"],
    )

    # 5. DROP TABLE users
    op.drop_table("users")

    # 6. CREATE TABLE asignaciones
    op.create_table(
        "asignaciones",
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
        sa.Column(
            "usuario_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("usuarios.id"),
            nullable=False,
        ),
        sa.Column("rol", sa.String(50), nullable=False),
        sa.Column(
            "materia_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("materias.id"),
            nullable=True,
        ),
        sa.Column(
            "carrera_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("carreras.id"),
            nullable=True,
        ),
        sa.Column(
            "cohorte_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("cohortes.id"),
            nullable=True,
        ),
        sa.Column("comisiones", postgresql.ARRAY(sa.String()), nullable=True),
        sa.Column(
            "responsable_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("usuarios.id"),
            nullable=True,
        ),
        sa.Column("desde", sa.Date(), nullable=False),
        sa.Column("hasta", sa.Date(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
    )


def downgrade() -> None:
    op.drop_table("asignaciones")

    op.create_table(
        "users",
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
        sa.Column("email", sa.String(255), nullable=False, index=True),
        sa.Column("password_hash", sa.String(255), nullable=False),
        sa.Column("totp_secret", sa.String(255), nullable=True),
        sa.Column("totp_enabled", sa.Boolean(), nullable=False, server_default="false"),
        sa.Column("nombre", sa.String(255), nullable=True),
        sa.Column("apellido", sa.String(255), nullable=True),
        sa.Column("reset_token_hash", sa.String(64), nullable=True),
        sa.Column("reset_token_expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.UniqueConstraint(
            "tenant_id", "email", name="uq_user_tenant_email"
        ),
    )

    op.execute("""
        INSERT INTO users (
            id, tenant_id, email, password_hash, totp_secret, totp_enabled,
            nombre, apellido, reset_token_hash, reset_token_expires_at,
            created_at, updated_at, deleted_at
        )
        SELECT
            id, tenant_id, email, password_hash, totp_secret, totp_enabled,
            nombre, apellido, reset_token_hash, reset_token_expires_at,
            created_at, updated_at, deleted_at
        FROM usuarios
    """)

    op.drop_constraint(
        "session_tokens_user_id_fkey",
        "session_tokens",
        type_="foreignkey",
    )

    op.create_foreign_key(
        "session_tokens_user_id_fkey",
        "session_tokens",
        "users",
        ["user_id"],
        ["id"],
    )

    op.drop_table("usuarios")
