## Context

C-02 implementó el modelo Tenant, EntityMixin, el contexto de tenant (ContextVar), el cifrado AES-256, el repositorio genérico y las excepciones base. El sistema tiene identidad de tenant pero no de usuario — no hay login, no hay JWT, no hay sesiones.

C-03 construye el sistema de autenticación completo siguiendo ADR-001 (auth propio, JWT access 15min + refresh rotation, Argon2id, 2FA TOTP opcional). Es governance CRÍTICO porque es la puerta de entrada: cualquier error de diseño acá compromete todo el sistema.

## Goals / Non-Goals

**Goals:**

- Login con email + password (Argon2id) → JWT access 15min + refresh token con rotación.
- Refresh rotation: cada refresh invalida el token anterior (reuso = sesión robada detectada).
- Logout explícito con revocación de sesión.
- 2FA TOTP opcional por usuario: enrolar, verificar, gate entre login y emisión.
- Recuperación de contraseña: forgot (token único, hash, exp corta) + reset.
- Rate limiting: 5 intentos/60s por IP+email en login (en proceso, sin Redis).
- `get_current_user` dependency: extrae user_id + tenant_id del JWT, setea contexto de tenant.
- Migraciones: `users` (002) y `session_tokens` (003).
- Strict TDD: login OK/KO, refresh rotation, 2FA flow, rate limit, token inválido.

**Non-Goals:**

- RBAC, permisos finos, `require_permission` (→ C-04).
- Impersonación (→ C-05).
- Frontend de login, 2FA UI, páginas (→ C-21).
- Envío real de emails SMTP para forgot/reset (se devuelve el token en la respuesta para MVP).
- Redis u otro rate limiting distribuido (post-MVP si escala).
- Roles en JWT (los claims `roles` se incluyen vacíos hasta C-04).

## Decisions

### D1 — Argon2id con python-jose para JWT

Se usa `argon2-cffi` para hashing de passwords (ya en pyproject.toml) y `python-jose[cryptography]` para JWT sign/verify (ya en pyproject.toml).

```python
from argon2 import PasswordHasher
from jose import jwt, JWTError

_ph = PasswordHasher()
ALGORITHM = "HS256"

def hash_password(password: str) -> str:
    return _ph.hash(password)

def verify_password(password: str, hash: str) -> bool:
    try:
        return _ph.verify(hash, password)
    except:
        return False

def create_access_token(data: dict, secret: str, expires_minutes: int = 15) -> str:
    to_encode = data.copy()
    to_encode.update({"exp": datetime.now(timezone.utc) + timedelta(minutes=expires_minutes), "type": "access"})
    return jwt.encode(to_encode, secret, algorithm=ALGORITHM)

def create_refresh_token(data: dict, secret: str, expires_minutes: int = 1440) -> str:
    to_encode = data.copy()
    to_encode.update({"exp": datetime.now(timezone.utc) + timedelta(minutes=expires_minutes), "type": "refresh"})
    return jwt.encode(to_encode, secret, algorithm=ALGORITHM)

def decode_token(token: str, secret: str) -> dict:
    try:
        return jwt.decode(token, secret, algorithms=[ALGORITHM])
    except JWTError:
        raise UnauthorizedError("Invalid token")
```

**Alternativa descartada**: `fastapi-users` o `authlib`. Se descarta porque ADR-001 especifica auth propio y el control fino del flujo (2FA gate, refresh rotation custom) justifica no usar una lib externa que generaliza.

### D2 — Refresh rotation con tabla de sesiones

Cada refresh token emitido se almacena como hash SHA-256 en `session_tokens`:

```python
class SessionToken(EntityMixin):
    __tablename__ = "session_tokens"
    
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"), nullable=False)
    refresh_hash: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
```

Flujo de refresh:
1. Recibe refresh token → decodifica JWT → obtiene `jti` (token ID).
2. Busca por `jti` en DB → si no existe o está revocado → rechaza (potencial robo).
3. Invalida el token actual (revoked_at = now).
4. Emite NUEVO par access+refresh.
5. El refresh anterior ya no sirve.

Si alguien reusa un refresh ya rotado → se detecta reuso → se invalidan TODAS las sesiones del usuario (fuerza re-login).

**Por qué tabla y no lista negra en memoria**: porque la rotación requiere saber cuál es el refresh VIGENTE de cada sesión. Una lista negra solo sirve para invalidar, no para saber cuál es el actual. Adicionalmente, la tabla permite auditoría.

### D3 — 2FA TOTP con pyotp

```python
import pyotp

def generate_totp_secret() -> str:
    return pyotp.random_base32()

def get_totp_uri(secret: str, email: str) -> str:
    return pyotp.totp.TOTP(secret).provisioning_uri(name=email, issuer_name="activia-trace")

def verify_totp(secret: str, code: str) -> bool:
    totp = pyotp.TOTP(secret)
    return totp.verify(code, valid_window=1)
```

El `valid_window=1` permite códigos 30s antes/después para compensar desincronización de reloj.

Flujo:
1. `POST /2fa/enrol` → genera secreto, lo almacena en `user.totp_secret` (cifrado con AES-256), devuelve URI.
2. `POST /2fa/verify` → recibe código TOTP, si es válido marca `user.totp_enabled = True`.
3. En login: si `user.totp_enabled` → respuesta `{"requires_2fa": true, "session_token": "..."}`. El cliente debe llamar `POST /2fa/verify` con el código antes de recibir los tokens finales. Alternativa: el login devuelve un `pre_auth_token` (JWT de un solo uso, 5min) que se intercambia por los tokens reales tras verificar 2FA.

Se implementa la segunda opción (pre_auth_token) porque es más segura: el cliente nunca tiene acceso parcial.

### D4 — Rate limiting en proceso (dict en memoria)

```python
from collections import defaultdict
from datetime import datetime, timedelta

_attempts: dict[str, list[datetime]] = defaultdict(list)
RATE_LIMIT = 5
RATE_WINDOW = 60  # seconds

def check_rate_limit(key: str) -> None:
    now = datetime.now(timezone.utc)
    window_start = now - timedelta(seconds=RATE_WINDOW)
    _attempts[key] = [t for t in _attempts[key] if t > window_start]
    if len(_attempts[key]) >= RATE_LIMIT:
        raise RateLimitError()
    _attempts[key].append(now)
```

Key = `f"{ip}:{email}"`. En MVP es suficiente. Post-MVP se migra a Redis.

### D5 — Modelo User con email único

```python
class User(EntityMixin):
    __tablename__ = "users"
    
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    totp_secret: Mapped[str | None] = mapped_column(String(255), nullable=True)
    totp_enabled: Mapped[bool] = mapped_column(Boolean, default=False)
    nombre: Mapped[str | None] = mapped_column(String(255), nullable=True)
    apellido: Mapped[str | None] = mapped_column(String(255), nullable=True)
```

El email se normaliza a lowercase antes de almacenar. `totp_secret` se almacena cifrado con AES-256 (Cipher de C-02).

### D6 — get_current_user dependency

```python
async def get_current_user(
    db: AsyncSession = Depends(get_db),
    token: str = Depends(oauth2_scheme),
) -> User:
    payload = decode_token(token, Settings().SECRET_KEY)
    if payload.get("type") != "access":
        raise UnauthorizedError("Invalid token type")
    
    user_id = payload.get("sub")
    if user_id is None:
        raise UnauthorizedError("Invalid token claims")
    
    user = await db.get(User, uuid.UUID(user_id))
    if user is None or user.deleted_at is not None:
        raise UnauthorizedError("User not found")
    
    set_current_tenant_id(user.tenant_id)
    return user
```

Se usa `fastapi.security.OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")` para el esquema de swagger.

### D7 — Router de auth con prefijo /api/v1/auth

```python
router = APIRouter(prefix="/api/v1/auth", tags=["auth"])

@router.post("/login")
@router.post("/refresh")
@router.post("/logout")
@router.post("/2fa/enrol")
@router.post("/2fa/verify")
@router.post("/forgot")
@router.post("/reset")
```

Se registra en `main.py` junto al health router.

### D8 — Config actualizada

Se agregan a Settings:
```python
REFRESH_TOKEN_EXPIRE_MINUTES: int = Field(default=1440, ge=1)  # 24h
RATE_LIMIT_ATTEMPTS: int = Field(default=5, ge=1)
RATE_LIMIT_WINDOW: int = Field(default=60, ge=1)
```

### D9 — Strict TDD para toda la lógica de auth

| Feature | RED | GREEN |
|---------|-----|-------|
| Login OK | Test: email+pass válido → 200 + tokens | Implementar AuthService.login |
| Login KO | Test: pass incorrecto → 401 | Argon2 verify falla |
| Refresh rotation | Test: refresh → nuevo par; refresh anterior → 401 | Invalidar en DB |
| Reuso detectado | Test: refresh reusado → invalida TODAS las sesiones | Marcar revoked + forzar re-login |
| 2FA gate | Test: login con 2FA → pre_auth_token + requires_2fa | Flujo de 2 pasos |
| Rate limit | Test: 6 intentos → 429 | Check + raise |
| get_current_user | Test: token inválido → 401 | decode_token falla |

## Risks / Trade-offs

- **[Rate limiting en memoria no sobrevive reinicios]** → Trade-off: aceptado para MVP. Si el servidor se reinicia, el contador de intentos se resetea. Post-MVP se migra a Redis.
- **[Refresh rotation en tabla de sesiones agrega latencia vs stateless]** → Trade-off: la seguridad de detectar reuso justifica el round-trip a DB. Un refresh token stateless no se puede invalidar individualmente.
- **[Pre-auth token para 2FA agrega complejidad al flujo de login]** → Trade-off: es más seguro que dar acceso parcial. El pre-auth token expira en 5 minutos.
- **[python-jose puede tener CVE conocidos]** → Mitigación: es la lib más usada para JWT en Python. Si aparecen CVEs, migrar a `PyJWT` o `authlib` es un cambio localizado en `core/security.py`.
- **[Email único global puede colisionar entre tenants]** → Decisión: el email debe ser único dentro del tenant, no global. La constraint unique debe ser `(tenant_id, email)`. Se corrige en el modelo.
- **[Forgot token se devuelve en response (sin email real)]** → Trade-off: para desarrollo es así. En producción se reemplaza por envío de email.

## Migration Plan

1. Crear migración 002: `users` table (con unique constraint compuesta tenant_id + email).
2. Crear migración 003: `session_tokens` table.
3. Ejecutar `alembic upgrade head`.
4. Rollback: `alembic downgrade -1` dos veces.

## Open Questions

- **¿Forgot token se envía por email o se devuelve en response?** Decisión: se devuelve en response para MVP. Cuando haya infraestructura de email, se reemplaza.
- **¿Refresh token expiry?** Decisión: 24h (1440 min). Configurable via Settings.
- **¿Pre-auth token para 2FA con qué secret?** Decisión: mismo SECRET_KEY, con type="pre_auth" y exp=5min.
