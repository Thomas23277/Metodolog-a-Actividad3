import uuid
import logging

from fastapi import APIRouter, Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from sqlalchemy import select

from app.core.dependencies import get_current_user, get_db, oauth2_scheme, resolve_tenant_id
from app.core.exceptions import UnauthorizedError
from app.core.rate_limit import check_rate_limit
from app.core.tenancy import set_current_tenant_id
from app.models.asignacion import Asignacion
from app.models.tenant import Tenant
from app.models.usuario import Usuario
from app.schemas.auth import (
    ForgotRequest,
    ForgotResponse,
    LoginRequest,
    LoginResponse,
    LogoutRequest,
    RefreshRequest,
    ResetRequest,
    TokenResponse,
    TwoFAEnrolResponse,
    TwoFAVerifyRequest,
    UserInfoResponse,
)
from app.services.auth_service import AuthService

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/auth", tags=["auth"])


@router.post("/login", response_model=LoginResponse)
async def login(
    body: LoginRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
) -> LoginResponse:
    # Resolve tenant from slug (login is the only endpoint where user doesn't know their tenant UUID yet)
    result = await db.execute(select(Tenant).where(Tenant.slug == body.tenant_slug, Tenant.deleted_at.is_(None)))
    tenant = result.scalar_one_or_none()
    if tenant is None:
        raise UnauthorizedError("Institución no encontrada")
    set_current_tenant_id(tenant.id)

    ip = request.client.host if request.client else "unknown"
    key = f"{ip}:{body.email.lower().strip()}"
    check_rate_limit(key)

    service = AuthService()
    user = await service.authenticate(db, body.email, body.password)

    if user.totp_enabled:
        pre_auth_token = service.initiate_2fa(user)
        return LoginResponse(
            access_token="",
            refresh_token="",
            requires_2fa=True,
            pre_auth_token=pre_auth_token,
        )

    access_token, refresh_token = await service.create_session(db, user)
    await db.commit()
    return LoginResponse(
        access_token=access_token,
        refresh_token=refresh_token,
    )


@router.post("/refresh", response_model=TokenResponse)
async def refresh(
    body: RefreshRequest,
    db: AsyncSession = Depends(get_db),
) -> TokenResponse:
    service = AuthService()
    access_token, refresh_token = await service.refresh_access_token(
        db, body.refresh_token
    )
    await db.commit()
    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
    )


@router.post("/logout")
async def logout(
    body: LogoutRequest,
    db: AsyncSession = Depends(get_db),
) -> dict[str, str]:
    service = AuthService()
    await service.revoke_session(db, body.refresh_token)
    await db.commit()
    return {"message": "Logged out successfully"}


@router.post("/2fa/enrol", response_model=TwoFAEnrolResponse)
async def enrol_2fa(
    current_user: Usuario = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> TwoFAEnrolResponse:
    service = AuthService()
    uri = service.enrol_2fa(current_user)
    await db.commit()
    return TwoFAEnrolResponse(uri=uri, secret="")


@router.post("/2fa/verify", response_model=TokenResponse)
async def verify_2fa(
    body: TwoFAVerifyRequest,
    db: AsyncSession = Depends(get_db),
    token: str = Depends(oauth2_scheme),
) -> TokenResponse:
    service = AuthService()
    if body.pre_auth_token:
        access_token, refresh_token = await service.complete_2fa(
            db, body.pre_auth_token, body.code
        )
        await db.commit()
        return TokenResponse(
            access_token=access_token,
            refresh_token=refresh_token,
        )

    current_user = await get_current_user(db=db, token=token)
    verified = await service.verify_2fa_enrol(db, current_user, body.code)
    await db.commit()
    if not verified:
        raise UnauthorizedError("Invalid TOTP code")

    return TokenResponse(
        access_token="",
        refresh_token="",
    )


@router.post("/forgot", response_model=ForgotResponse)
async def forgot(
    body: ForgotRequest,
    db: AsyncSession = Depends(get_db),
    _: uuid.UUID = Depends(resolve_tenant_id),
) -> ForgotResponse:
    service = AuthService()
    token = await service.initiate_password_reset(db, body.email)
    await db.commit()
    return ForgotResponse(token=token)


@router.get("/me", response_model=UserInfoResponse)
async def me(
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
) -> UserInfoResponse:
    from app.services.permission_service import PermissionService

    perm_svc = PermissionService(db)
    permisos = await perm_svc.get_user_permissions(current_user.id)

    roles_stmt = select(Asignacion.rol).where(
        Asignacion.usuario_id == current_user.id,
        Asignacion.deleted_at.is_(None),
    )
    result = await db.execute(roles_stmt)
    roles = list(result.scalars().all())

    return UserInfoResponse(
        id=str(current_user.id),
        email=current_user.email,
        nombre=current_user.nombre,
        apellido=current_user.apellido,
        roles=roles,
        permisos=sorted(permisos),
    )


@router.post("/reset")
async def reset(
    body: ResetRequest,
    db: AsyncSession = Depends(get_db),
) -> dict[str, str]:
    service = AuthService()
    await service.reset_password(db, body.token, body.new_password)
    await db.commit()
    return {"message": "Password reset successfully"}
