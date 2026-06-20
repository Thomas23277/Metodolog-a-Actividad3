"""version_padron + entrada_padron

Revision ID: 6e8f1c2a3b4d
Revises: 291719ccb032
Create Date: 2026-06-19 20:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '6e8f1c2a3b4d'
down_revision: Union[str, None] = '291719ccb032'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table('version_padron',
        sa.Column('materia_id', sa.UUID(), nullable=False),
        sa.Column('cohorte_id', sa.UUID(), nullable=False),
        sa.Column('cargado_por', sa.UUID(), nullable=False),
        sa.Column('cargado_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('activa', sa.Boolean(), nullable=False),
        sa.Column('id', sa.UUID(), nullable=False),
        sa.Column('tenant_id', sa.UUID(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(['materia_id'], ['materias.id'], ),
        sa.ForeignKeyConstraint(['cohorte_id'], ['cohortes.id'], ),
        sa.ForeignKeyConstraint(['cargado_por'], ['usuarios.id'], ),
        sa.ForeignKeyConstraint(['tenant_id'], ['tenants.id'], ),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('tenant_id', 'materia_id', 'cohorte_id', 'activa', name='uq_version_padron_activa'),
    )
    op.create_index('ix_version_padron_materia_cohorte', 'version_padron', ['tenant_id', 'materia_id', 'cohorte_id'])

    op.create_table('entrada_padron',
        sa.Column('id', sa.UUID(), nullable=False),
        sa.Column('version_id', sa.UUID(), nullable=False),
        sa.Column('tenant_id', sa.UUID(), nullable=False),
        sa.Column('usuario_id', sa.UUID(), nullable=True),
        sa.Column('nombre', sa.String(length=255), nullable=False),
        sa.Column('apellidos', sa.String(length=255), nullable=False),
        sa.Column('email', sa.String(length=255), nullable=False),
        sa.Column('comision', sa.String(length=100), nullable=True),
        sa.Column('regional', sa.String(length=100), nullable=True),
        sa.ForeignKeyConstraint(['version_id'], ['version_padron.id'], ),
        sa.ForeignKeyConstraint(['tenant_id'], ['tenants.id'], ),
        sa.ForeignKeyConstraint(['usuario_id'], ['usuarios.id'], ),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('ix_entrada_padron_version', 'entrada_padron', ['version_id'])


def downgrade() -> None:
    op.drop_index('ix_entrada_padron_version', table_name='entrada_padron')
    op.drop_table('entrada_padron')
    op.drop_index('ix_version_padron_materia_cohorte', table_name='version_padron')
    op.drop_table('version_padron')
