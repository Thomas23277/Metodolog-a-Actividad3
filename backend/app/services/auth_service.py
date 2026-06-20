import hashlib
import uuid
from datetime import datetime, timedelta, timezone

import pyotp
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from datetime import date

from app.core.config import Settings
from app.core.exceptions import AppException, UnauthorizedError
from app.core.security import (
    Cipher,
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)
from app.core.tenancy import get_current_tenant_id, set_current_tenant_id
from app.models.asignacion import Asignacion
from app.models.role import Rol
from app.models.session import SessionToken
from app.models.tenant import Tenant
from app.models.usuario import Usuario
from app.schemas.auth import RegisterResponse, UserInfoResponse


class AuthService:
    def __init__(self) -> None:
        self._settings = Settings()

    async def authenticate(
        self, db: AsyncSession, email: str, password: str
    ) -> Usuario:
        email = email.lower().strip()
        tenant_id = get_current_tenant_id()
        stmt = select(Usuario).where(
            Usuario.email == email,
            Usuario.tenant_id == tenant_id,
            Usuario.deleted_at.is_(None),
        )
        result = await db.execute(stmt)
        user = result.scalar_one_or_none()
        if user is None or not verify_password(password, user.password_hash):
            raise UnauthorizedError("Invalid email or password")
        return user

    async def create_session(
        self, db: AsyncSession, user: Usuario
    ) -> tuple[str, str]:
        settings = Settings()
        now = datetime.now(timezone.utc)
        token_id = str(uuid.uuid4())

        access_token = create_access_token(
            data={
                "sub": str(user.id),
                "tenant_id": str(user.tenant_id),
                "roles": [],
                "jti": token_id,
            },
            secret=settings.SECRET_KEY,
            expires_minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES,
        )

        refresh_token = create_refresh_token(
            data={
                "sub": str(user.id),
                "tenant_id": str(user.tenant_id),
                "jti": token_id,
            },
            secret=settings.SECRET_KEY,
            expires_minutes=settings.REFRESH_TOKEN_EXPIRE_MINUTES,
        )

        refresh_hash = hashlib.sha256(refresh_token.encode()).hexdigest()
        expires_at = now + timedelta(minutes=settings.REFRESH_TOKEN_EXPIRE_MINUTES)

        session = SessionToken(
            user_id=user.id,
            refresh_hash=refresh_hash,
            expires_at=expires_at,
            tenant_id=user.tenant_id,
        )
        db.add(session)
        await db.flush()

        return access_token, refresh_token

    async def refresh_access_token(
        self, db: AsyncSession, refresh_token: str
    ) -> tuple[str, str]:
        settings = Settings()
        payload = decode_token(refresh_token, settings.SECRET_KEY)
        if payload.get("type") != "refresh":
            raise UnauthorizedError("Invalid token type")

        refresh_hash = hashlib.sha256(refresh_token.encode()).hexdigest()

        stmt = select(SessionToken).where(
            SessionToken.refresh_hash == refresh_hash,
            SessionToken.revoked_at.is_(None),
        )
        result = await db.execute(stmt)
        session = result.scalar_one_or_none()

        if session is None:
            stmt_reuse = select(SessionToken).where(
                SessionToken.refresh_hash == refresh_hash,
            )
            result_reuse = await db.execute(stmt_reuse)
            revoked_session = result_reuse.scalar_one_or_none()
            if revoked_session is not None:
                await self._revoke_all_user_sessions(db, revoked_session.user_id)
            raise UnauthorizedError("Refresh token revoked or not found")

        now = datetime.now(timezone.utc)
        if session.expires_at < now:
            session.revoked_at = now
            await db.flush()
            raise UnauthorizedError("Refresh token expired")

        session.revoked_at = now

        stmt_user = select(Usuario).where(
            Usuario.id == session.user_id, Usuario.deleted_at.is_(None)
        )
        result_user = await db.execute(stmt_user)
        user = result_user.scalar_one_or_none()
        if user is None:
            raise UnauthorizedError("User not found")

        new_access, new_refresh = await self.create_session(db, user)
        await db.flush()
        return new_access, new_refresh

    async def _revoke_all_user_sessions(
        self, db: AsyncSession, user_id: uuid.UUID
    ) -> None:
        now = datetime.now(timezone.utc)
        stmt = select(SessionToken).where(
            SessionToken.user_id == user_id,
            SessionToken.revoked_at.is_(None),
        )
        result = await db.execute(stmt)
        sessions = result.scalars().all()
        for s in sessions:
            s.revoked_at = now

    async def revoke_session(
        self, db: AsyncSession, refresh_token: str
    ) -> None:
        settings = Settings()
        payload = decode_token(refresh_token, settings.SECRET_KEY)
        if payload.get("type") != "refresh":
            raise UnauthorizedError("Invalid token type")

        refresh_hash = hashlib.sha256(refresh_token.encode()).hexdigest()
        stmt = select(SessionToken).where(
            SessionToken.refresh_hash == refresh_hash,
            SessionToken.revoked_at.is_(None),
        )
        result = await db.execute(stmt)
        session = result.scalar_one_or_none()
        if session is None:
            return
        session.revoked_at = datetime.now(timezone.utc)

    def initiate_2fa(self, user: Usuario) -> str:
        settings = Settings()
        pre_auth_token = create_access_token(
            data={
                "sub": str(user.id),
                "tenant_id": str(user.tenant_id),
                "roles": [],
            },
            secret=settings.SECRET_KEY,
            expires_minutes=5,
            token_type="pre_auth",
        )
        return pre_auth_token

    async def complete_2fa(
        self, db: AsyncSession, pre_auth_token: str, totp_code: str
    ) -> tuple[str, str]:
        settings = Settings()
        payload = decode_token(pre_auth_token, settings.SECRET_KEY)
        if payload.get("type") != "pre_auth":
            raise UnauthorizedError("Invalid token type")

        user_id = payload.get("sub")
        if user_id is None:
            raise UnauthorizedError("Invalid token claims")

        stmt = select(Usuario).where(
            Usuario.id == uuid.UUID(user_id), Usuario.deleted_at.is_(None)
        )
        result = await db.execute(stmt)
        user = result.scalar_one_or_none()
        if user is None:
            raise UnauthorizedError("User not found")

        if not user.totp_secret:
            raise UnauthorizedError("2FA not enrolled")

        cipher = Cipher(settings.ENCRYPTION_KEY)
        decrypted_secret = cipher.decrypt(user.totp_secret)
        totp = pyotp.TOTP(decrypted_secret)
        if not totp.verify(totp_code, valid_window=1):
            raise UnauthorizedError("Invalid TOTP code")

        set_current_tenant_id(user.tenant_id)
        return await self.create_session(db, user)

    def enrol_2fa(self, user: Usuario) -> str:
        settings = Settings()
        secret = pyotp.random_base32()
        cipher = Cipher(settings.ENCRYPTION_KEY)
        user.totp_secret = cipher.encrypt(secret)
        uri = pyotp.totp.TOTP(secret).provisioning_uri(
            name=user.email, issuer_name="activia-trace"
        )
        return uri

    async def verify_2fa_enrol(
        self, db: AsyncSession, user: Usuario, code: str
    ) -> bool:
        if not user.totp_secret:
            raise UnauthorizedError("2FA not enrolled")

        settings = Settings()
        cipher = Cipher(settings.ENCRYPTION_KEY)
        decrypted_secret = cipher.decrypt(user.totp_secret)
        totp = pyotp.TOTP(decrypted_secret)
        if totp.verify(code, valid_window=1):
            user.totp_enabled = True
            await db.flush()
            return True
        return False

    async def initiate_password_reset(
        self, db: AsyncSession, email: str
    ) -> str:
        email = email.lower().strip()
        tenant_id = get_current_tenant_id()
        stmt = select(Usuario).where(
            Usuario.email == email,
            Usuario.tenant_id == tenant_id,
            Usuario.deleted_at.is_(None),
        )
        result = await db.execute(stmt)
        user = result.scalar_one_or_none()
        if user is None:
            return "ok"

        settings = Settings()
        token = str(uuid.uuid4())
        token_hash = hashlib.sha256(token.encode()).hexdigest()
        user.reset_token_hash = token_hash
        user.reset_token_expires_at = datetime.now(timezone.utc) + timedelta(
            minutes=15
        )
        await db.flush()
        return token

    async def reset_password(
        self, db: AsyncSession, token: str, new_password: str
    ) -> None:
        token_hash = hashlib.sha256(token.encode()).hexdigest()
        now = datetime.now(timezone.utc)

        stmt = select(Usuario).where(
            Usuario.reset_token_hash == token_hash,
            Usuario.reset_token_expires_at >= now,
            Usuario.deleted_at.is_(None),
        )
        result = await db.execute(stmt)
        user = result.scalar_one_or_none()

        if user is None:
            raise UnauthorizedError("Invalid or expired reset token")

        user.password_hash = hash_password(new_password)
        user.reset_token_hash = None
        user.reset_token_expires_at = None
        await self._revoke_all_user_sessions(db, user.id)
        await db.flush()
