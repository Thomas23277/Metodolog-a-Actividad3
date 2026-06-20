import re
import unicodedata
import uuid
from datetime import datetime

from sqlalchemy import DateTime, String, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base

SLUG_PATTERN = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")


class Tenant(Base):
    __tablename__ = "tenants"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    nombre: Mapped[str] = mapped_column(String(255), nullable=False)
    slug: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    config: Mapped[dict] = mapped_column(JSONB, default=dict)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
    deleted_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    @staticmethod
    def _generate_slug(nombre: str) -> str:
        normalized = unicodedata.normalize("NFKD", nombre)
        ascii_text = normalized.encode("ascii", "ignore").decode("ascii")
        slug = ascii_text.lower().strip()
        slug = re.sub(r"[^a-z0-9\s-]", "", slug)
        slug = re.sub(r"[\s-]+", "-", slug)
        return slug.strip("-")

    def __init__(self, **kwargs: object) -> None:
        if "slug" not in kwargs or kwargs.get("slug") is None:
            raw_nombre = kwargs.get("nombre", "")
            kwargs["slug"] = self._generate_slug(
                str(raw_nombre) if raw_nombre else ""
            )
        elif isinstance(kwargs.get("slug"), str):
            slug: str = kwargs["slug"]
            if not SLUG_PATTERN.match(slug):
                raise ValueError(f"Invalid slug format: {slug}")
        super().__init__(**kwargs)
