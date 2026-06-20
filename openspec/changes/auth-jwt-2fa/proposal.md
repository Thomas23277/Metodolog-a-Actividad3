## Why

C-02 dejó el modelo Tenant, el aislamiento multi-tenant, el cifrado AES-256 y el repositorio genérico. Pero hoy el sistema no tiene usuarios, no tiene autenticación, no tiene sesiones. Cualquier request llega sin identidad — no hay forma de saber quién es el usuario, a qué tenant pertenece ni qué puede hacer.

Sin auth, ningún change posterior puede existir:
- C-04 (RBAC) necesita usuarios autenticados para asignar permisos.
- C-06+ (estructura académica) necesita saber qué tenant y qué usuario crea/modifica datos.
- La regla de oro del sistema —"identidad SOLO desde la sesión autenticada"— hoy es imposible de cumplir.

C-03 implementa el sistema de autenticación completo: login con email + password (Argon2id), JWT access token de vida corta, refresh token con rotación, 2FA TOTP opcional, recuperación de contraseña, rate limiting, y la dependency `get_current_user` que conecta la identidad del JWT con el contexto de tenant (C-02). Governance **CRÍTICO** porque es la puerta de entrada a todo el sistema.

## What Changes

- **Modelo `User`** con email único (indexado), password_hash (Argon2id), 2fa_secret, 2fa_enabled, timestamps y soft delete. Hereda EntityMixin (tiene tenant_id).
- **Modelo `SessionToken`** con refresh_token_hash, user_id FK, expires_at, revoked_at. Tabla de sesiones para rotación e invalidación.
- **`POST /api/v1/auth/login`** — valida email+password con Argon2id, si 2FA está habilitado requiere segundo factor, emite JWT access (15min) + refresh token con rotación.
- **`POST /api/v1/auth/refresh`** — recibe refresh token, verifica hash contra DB, invalida el anterior, emite nuevo par.
- **`POST /api/v1/auth/logout`** — revoca la sesión activa (marca refresh como revoked).
- **`POST /api/v1/auth/2fa/enrol`** — genera secreto TOTP, lo devuelve como URI (para Google Authenticator/Authy).
- **`POST /api/v1/auth/2fa/verify`** — verifica código TOTP, marca 2FA como habilitado.
- **`POST /api/v1/auth/forgot`** — genera token único de un solo uso, lo almacena hashado con expiración corta (15min), lo devuelve (en producción se envía por email).
- **`POST /api/v1/auth/reset`** — valida token + nueva password, hashea y actualiza.
- **Rate limiting** 5 intentos por 60s por IP+email en login. Usa memoria en proceso (dict) — para MVP es suficiente; si escala se migra a Redis.
- **`get_current_user` dependency** — extrae JWT del header Authorization, verifica firma, resuelve user_id + tenant_id, setea el contexto de tenant (C-02).
- **JWT claims**: `sub` (user_id UUID), `tenant_id`, `roles` (vacío hasta C-04), `exp`, `iat`, `type` ("access" | "refresh").
- **Migración 002**: tabla `users`. **Migración 003**: tabla `session_tokens`.
- **Tests**: login OK/KO, refresh rotation (reuso invalida), 2FA enrol+verify+gate, rate limit alcanzado, token inválido → 401, identidad inmutable desde parámetros.

### Lo que NO incluye C-03

```
✗ RBAC / permisos finos / require_permission    → C-04
✗ Impersonación                                 → C-05
✗ Frontend (login page, 2FA UI)                → C-21
✗ Envío real de emails (forgot/reset)          → infraestructura futura
✗ Redis para rate limiting distribuido          → post-MVP
```

## Capabilities

### New Capabilities

- `user-auth`: login con Argon2id, JWT access + refresh rotation, logout.
- `two-factor-auth`: TOTP enrol/verify, gate en login.
- `password-recovery`: forgot + reset con token único de un solo uso.
- `rate-limiting`: 5 intentos/60s por IP+email en login.
- `session-management`: refresh rotation (reuso invalida sesión anterior).
- `current-user-dependency`: `get_current_user` que resuelve identidad + tenant del JWT.

### Modified Capabilities

- `core/security.py`: se agrega JWT sign/verify + Argon2 password hash/verify al Cipher existente.
- `core/tenancy.py`: ahora se conecta con `get_current_user` para setear el tenant_id desde el JWT.
- `core/dependencies.py`: se agrega `get_current_user`, `get_current_tenant_id` (wrapper).
- `core/config.py`: posiblemente agregar `TOKEN_EXPIRE_MINUTES` separado para refresh, `RATE_LIMIT_WINDOW`.
- `app/models/__init__.py`: exportar User y SessionToken.

## Impact

- **Nuevos modelos**: `User`, `SessionToken` — 2 tablas nuevas.
- **Nuevos endpoints**: 7 rutas de auth (login, refresh, logout, 2fa/enrol, 2fa/verify, forgot, reset).
- **Nuevo servicio**: `AuthService` con Argon2 verify, JWT emit/verify, refresh rotation, 2FA TOTP.
- **Nuevas dependencias**: `pyotp` para TOTP (argon2-cffi y python-jose ya están).
- **Modificado**: `core/security.py`, `core/tenancy.py`, `core/dependencies.py`, `core/config.py`.
- **Habilita** a C-04 (RBAC necesita usuarios autenticados) y C-06+ (necesitan saber qué usuario opera).
- **No rompe nada existente**: C-03 es aditivo, no modifica rutas ni comportamientos de C-01/C-02.
- **Governance**: CRÍTICO — auth es la puerta del sistema. Cuidado extremo con hashing, rotación, rate limiting y la regla de oro de identidad.
