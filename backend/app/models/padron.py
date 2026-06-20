from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, String, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.mixins import EntityMixin


class VersionPadron(EntityMixin):
    __tablename__ = "version_padron"

    __table_args__ = (
        UniqueConstraint(
            "tenant_id", "materia_id", "cohorte_id", "activa",
            name="uq_version_padron_activa",
        ),
    )

    materia_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("materias.id"), nullable=False
    )
    cohorte_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("cohortes.id"), nullable=False
    )
    cargado_por: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("usuarios.id"), nullable=False
    )
    cargado_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    activa: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    # relationships
    entradas: Mapped[list[EntradaPadron]] = relationship(
        back_populates="version", cascade="all, delete-orphan"
    )
    materia: Mapped[Materia] = relationship(foreign_keys=[materia_id])  # noqa: F821
    cohorte: Mapped[Cohorte] = relationship(foreign_keys=[cohorte_id])  # noqa: F821


class EntradaPadron(Base):
    __tablename__ = "entrada_padron"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    version_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("version_padron.id"), nullable=False
    )
    tenant_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("tenants.id"), nullable=False
    )
    usuario_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("usuarios.id"), nullable=True
    )
    nombre: Mapped[str] = mapped_column(String(255), nullable=False)
    apellidos: Mapped[str] = mapped_column(String(255), nullable=False)
    email: Mapped[str] = mapped_column(String(255), nullable=False)
    comision: Mapped[str | None] = mapped_column(String(100), nullable=True)
    regional: Mapped[str | None] = mapped_column(String(100), nullable=True)

    # relationships
    version: Mapped[VersionPadron] = relationship(back_populates="entradas")
