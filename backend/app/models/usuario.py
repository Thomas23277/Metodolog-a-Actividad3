import uuid
from datetime import datetime

from sqlalchemy import Boolean, DateTime, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.models.mixins import EntityMixin


class Usuario(EntityMixin):
    __tablename__ = "usuarios"

    __table_args__ = (
        UniqueConstraint("tenant_id", "email", name="uq_usuario_tenant_email"),
    )

    email: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    totp_secret: Mapped[str | None] = mapped_column(String(512), nullable=True)
    totp_enabled: Mapped[bool] = mapped_column(Boolean, default=False)
    nombre: Mapped[str | None] = mapped_column(String(255), nullable=True)
    apellido: Mapped[str | None] = mapped_column(String(255), nullable=True)
    reset_token_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)
    reset_token_expires_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    dni: Mapped[str | None] = mapped_column(String(512), nullable=True)
    cuil: Mapped[str | None] = mapped_column(String(512), nullable=True)
    cbu: Mapped[str | None] = mapped_column(String(512), nullable=True)
    alias_cbu: Mapped[str | None] = mapped_column(String(512), nullable=True)
    banco: Mapped[str | None] = mapped_column(String(255), nullable=True)
    regional: Mapped[str | None] = mapped_column(String(255), nullable=True)
    legajo: Mapped[str | None] = mapped_column(String(50), nullable=True)
    legajo_profesional: Mapped[str | None] = mapped_column(String(50), nullable=True)
    facturador: Mapped[bool] = mapped_column(Boolean, default=False)
    estado: Mapped[str] = mapped_column(String(20), nullable=False, default="activo")

    def __init__(self, **kwargs: object) -> None:
        if "email" in kwargs and isinstance(kwargs["email"], str):
            kwargs["email"] = kwargs["email"].lower().strip()
        super().__init__(**kwargs)
