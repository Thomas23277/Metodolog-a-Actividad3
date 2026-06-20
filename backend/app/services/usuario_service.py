import uuid
from typing import Sequence

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.core.exceptions import AppException, NotFoundException
from app.core.security import Cipher, hash_password
from app.core.tenancy import get_current_tenant_id
from app.models.usuario import Usuario
from app.repositories.base import BaseRepository


class UsuarioService:
    def __init__(self, db: AsyncSession):
        self._repo = BaseRepository(db, Usuario)
        self._db = db
        self._settings = Settings()
        self._cipher = Cipher(self._settings.ENCRYPTION_KEY)

    async def list(self) -> Sequence[Usuario]:
        return await self._repo.list()

    async def get(self, id: uuid.UUID) -> Usuario:
        obj = await self._repo.get(id)
        if obj is None:
            raise NotFoundException("Usuario", str(id))
        self._decrypt_pii(obj)
        return obj

    async def create(self, email: str, password: str, **kwargs: object) -> Usuario:
        tenant_id = get_current_tenant_id()
        email = email.lower().strip()
        existing = await self._find_by_email(email, tenant_id)
        if existing is not None:
            raise AppException("El email ya existe en este tenant", status_code=400)

        pii_fields = {"dni", "cuil", "cbu", "alias_cbu"}
        encrypted_kwargs = {}
        for key, value in kwargs.items():
            if key in pii_fields and value is not None:
                encrypted_kwargs[key] = self._cipher.encrypt(str(value))
            else:
                encrypted_kwargs[key] = value

        obj = Usuario(
            tenant_id=tenant_id,
            email=email,
            password_hash=hash_password(password),
            **encrypted_kwargs,
        )
        return await self._repo.create(obj)

    async def update(self, id: uuid.UUID, **kwargs: object) -> Usuario:
        obj = await self.get(id)

        if "email" in kwargs and kwargs["email"] is not None:
            new_email = str(kwargs["email"]).lower().strip()
            if new_email != obj.email:
                tenant_id = get_current_tenant_id()
                existing = await self._find_by_email(new_email, tenant_id)
                if existing is not None:
                    raise AppException("El email ya existe en este tenant", status_code=400)
            obj.email = new_email

        if "password" in kwargs and kwargs["password"] is not None:
            obj.password_hash = hash_password(str(kwargs["password"]))

        pii_fields = {"dni", "cuil", "cbu", "alias_cbu"}
        for key, value in kwargs.items():
            if key in ("email", "password"):
                continue
            if key in pii_fields and value is not None:
                setattr(obj, key, self._cipher.encrypt(str(value)))
            elif value is not None:
                setattr(obj, key, value)

        return await self._repo.update(obj)

    async def delete(self, id: uuid.UUID) -> None:
        obj = await self._repo.get(id)
        if obj is None:
            raise NotFoundException("Usuario", str(id))
        await self._repo.delete(obj)

    async def get_by_email(self, email: str) -> Usuario | None:
        tenant_id = get_current_tenant_id()
        return await self._find_by_email(email, tenant_id)

    async def _find_by_email(self, email: str, tenant_id: uuid.UUID) -> Usuario | None:
        stmt = select(Usuario).where(
            Usuario.email == email,
            Usuario.tenant_id == tenant_id,
            Usuario.deleted_at.is_(None),
        )
        result = await self._db.execute(stmt)
        return result.scalar_one_or_none()

    def _decrypt_pii(self, obj: Usuario) -> None:
        for field in ("dni", "cuil", "cbu", "alias_cbu"):
            encrypted = getattr(obj, field)
            if encrypted is not None:
                setattr(obj, field, self._cipher.decrypt(encrypted))
