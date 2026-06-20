## 1. Modelo User (models/user.py)

- [ ] 1.1 Implementar `User(EntityMixin)`: email (único por tenant), password_hash, totp_secret (cifrado), totp_enabled, nombre, apellido
- [ ] 1.2 Email normalizado a lowercase, unique constraint compuesta `(tenant_id, email)`
- [ ] 1.3 (RED) Test: crear user con email → se guarda y se recupera; email duplicado en mismo tenant → error; mismo email en distinto tenant → OK
- [ ] 1.4 (TRIANGULATE) Test: soft delete (deleted_at) funciona como en EntityMixin
- [ ] 1.5 Exportar User desde models/__init__.py

## 2. Modelo SessionToken (models/session.py)

- [ ] 2.1 Implementar `SessionToken(EntityMixin)`: user_id FK, refresh_hash (SHA-256), expires_at, revoked_at nullable
- [ ] 2.2 (RED) Test: crear sesión → se guarda; revocar → revoked_at no nulo
- [ ] 2.3 Exportar SessionToken desde models/__init__.py

## 3. Funciones JWT + Argon2 (core/security.py) — ampliar

- [ ] 3.1 Agregar `hash_password(password) → str` con argon2-cffi
- [ ] 3.2 Agregar `verify_password(password, hash) → bool`
- [ ] 3.3 Agregar `create_access_token(data, secret, expires_minutes) → str`
- [ ] 3.4 Agregar `create_refresh_token(data, secret, expires_minutes) → str`
- [ ] 3.5 Agregar `decode_token(token, secret) → dict` que raisea UnauthorizedError si inválido
- [ ] 3.6 (RED) Test: hash+verify round-trip; hash distintos para mismo pass (salt diferente)
- [ ] 3.7 (RED) Test: create_access_token → decode_token devuelve claims; token expirado → error
- [ ] 3.8 (RED) Test: token con firma inválida → UnauthorizedError
- [ ] 3.9 Verificar que Cipher existente sigue funcionando

## 4. Config extendida (core/config.py)

- [ ] 4.1 Agregar `REFRESH_TOKEN_EXPIRE_MINUTES: int = 1440` (24h)
- [ ] 4.2 Agregar `RATE_LIMIT_ATTEMPTS: int = 5`
- [ ] 4.3 Agregar `RATE_LIMIT_WINDOW: int = 60`
- [ ] 4.4 (RED) Test: nuevos campos se cargan con defaults; valores inválidos rechazados

## 5. Rate Limiting (core/rate_limit.py)

- [ ] 5.1 Implementar rate limiter en memoria: dict key → list[datetime], limpia ventana expirada
- [ ] 5.2 Implementar `check_rate_limit(key: str)` que raisea si excede
- [ ] 5.3 (RED) Test: 5 intentos OK, 6to → 429; ventana se resetea después de 60s
- [ ] 5.4 (TRIANGULATE) Test: keys diferentes no interfieren

## 6. AuthService (services/auth_service.py)

- [ ] 6.1 Implementar `AuthService`:
  - `authenticate(db, email, password) → User` — busca user por email+tenant, verifica password
  - `create_session(user) → (access_token, refresh_token)` — emite par, almacena refresh hash
  - `refresh_access_token(db, refresh_token) → (new_access, new_refresh)` — rota, invalida anterior
  - `revoke_session(db, refresh_token)` — marca revoked_at
  - `initiate_2fa(user) → pre_auth_token` — JWT type=pre_auth, exp=5min
  - `complete_2fa(db, pre_auth_token, totp_code) → (access, refresh)` — verifica TOTP + pre-auth
  - `enrol_2fa(user) → uri` — genera secreto TOTP, cifra, devuelve URI
  - `verify_2fa(user, code) → bool` — verifica código TOTP, marca enabled
  - `initiate_password_reset(db, email) → token` — genera token único, hash, almacena con exp
  - `reset_password(db, token, new_password)` — verifica token, actualiza password
- [ ] 6.2 (RED) Test: authenticate con credenciales OK → devuelve user; KO → UnauthorizedError
- [ ] 6.3 (RED) Test: refresh rotation → refresh anterior queda revoked; reuso → todas las sesiones revocadas
- [ ] 6.4 (RED) Test: 2FA gate → login con 2FA requiere código; TOTP correcto → tokens OK
- [ ] 6.5 (TRIANGULATE) Test: password reset token de un solo uso; token expirado

## 7. Router Auth (api/v1/routers/auth.py)

- [ ] 7.1 Implementar endpoints:
  - `POST /login` — email+pass → si 2FA deshabilitado → access+refresh; si 2FA habilitado → pre_auth_token
  - `POST /refresh` — refresh token → nuevo par
  - `POST /logout` — refresh token → revoca sesión
  - `POST /2fa/enrol` — (autenticado) → genera secreto, devuelve URI
  - `POST /2fa/verify` — pre_auth_token + code → access+refresh (o habilita 2FA si enrol)
  - `POST /forgot` — email → token (response directa para MVP)
  - `POST /reset` — token + new_password → actualiza
- [ ] 7.2 Rate limiter en login (5/60s por IP+email)
- [ ] 7.3 (RED) Test: POST /login con credenciales OK → 200 + tokens
- [ ] 7.4 (RED) Test: POST /login con pass incorrecto → 401
- [ ] 7.5 (RED) Test: POST /refresh con token válido → 200 + nuevo par; con token revocado → 401
- [ ] 7.6 (RED) Test: 6 intentos de login en 60s → 429
- [ ] 7.7 (TRIANGULATE) Test: 2FA flow completo (enrol → verify → login con gate → complete)

## 8. get_current_user dependency (core/dependencies.py)

- [ ] 8.1 Agregar `oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")`
- [ ] 8.2 Implementar `get_current_user(db, token)`: decodifica JWT → busca user → setea tenant_id → devuelve User
- [ ] 8.3 (RED) Test: token válido → devuelve user; token inválido → 401; user deleted → 401
- [ ] 8.4 Verificar que tenancy.py ContextVar se setea correctamente desde el JWT

## 9. Migraciones Alembic

- [ ] 9.1 Crear `alembic/versions/002_users.py` con tabla users (tenant_id FK, email unique compuesto)
- [ ] 9.2 Crear `alembic/versions/003_session_tokens.py` con tabla session_tokens (FK a users)
- [ ] 9.3 Ejecutar `alembic upgrade head` y verificar que crea ambas tablas
- [ ] 9.4 Verificar `alembic downgrade -1` dos veces limpia

## 10. Suite completa

- [ ] 10.1 Ejecutar `pytest -v` y confirmar TODOS los tests pasan (incluyendo C-01/C-02)
- [ ] 10.2 Verificar cobertura ≥80% en archivos nuevos
- [ ] 10.3 Verificar que ningún archivo supera 500 LOC
- [ ] 10.4 Verificar que schemas tienen extra='forbid' (login/refresh DTOs)
- [ ] 10.5 Agregar pyotp a pyproject.toml si no está
