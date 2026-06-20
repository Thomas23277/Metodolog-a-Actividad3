from pydantic import BaseModel, ConfigDict, Field


class LoginRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: str = Field(..., min_length=1, max_length=255)
    password: str = Field(..., min_length=1)
    tenant_slug: str = Field(..., min_length=1)


class LoginResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    requires_2fa: bool = False
    pre_auth_token: str | None = None


class RefreshRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    refresh_token: str = Field(..., min_length=1)


class TokenResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class LogoutRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    refresh_token: str = Field(..., min_length=1)


class TwoFAEnrolResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    uri: str
    secret: str


class TwoFAVerifyRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    code: str = Field(..., min_length=6, max_length=6)
    pre_auth_token: str | None = None


class ForgotRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: str = Field(..., min_length=1, max_length=255)


class ForgotResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    message: str = "If the email exists, a reset token has been generated"
    token: str | None = None


class ResetRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    token: str = Field(..., min_length=1)
    new_password: str = Field(..., min_length=8)


class RegisterRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    email: str = Field(..., min_length=1, max_length=255)
    password: str = Field(..., min_length=8)
    nombre: str | None = None
    apellido: str | None = None
    tenant_slug: str = Field(..., min_length=1)


class RegisterResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    user: UserInfoResponse


class UserInfoResponse(BaseModel):
    """User info returned by GET /auth/me."""
    model_config = ConfigDict(from_attributes=True)

    id: str
    email: str
    nombre: str | None = None
    apellido: str | None = None
    roles: list[str] = []
    permisos: list[str] = []
