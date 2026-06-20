## Context

El sistema actual solo permite crear usuarios mediante el panel de administración (`/api/admin/usuarios`), que requiere el permiso `usuarios:gestionar` (ADMIN). No existe un mecanismo de autoregistro. La pantalla de login (ya implementada en C-21) resuelve el tenant por `tenant_slug`, autentica con email+password, y emite JWTs.

El modelo `Usuario` ya existe con email (unique por tenant), `password_hash`, `nombre`, `apellido`. El modelo `Asignacion` ya relaciona usuarios con roles. El rol "docente" debe existir en la tabla `roles` (seed de C-04).

## Goals / Non-Goals

**Goals:**
- Permitir que cualquier persona cree una cuenta desde una página pública de registro
- Validar que el email no exista ya en el tenant, que el password tenga ≥8 caracteres, y que el tenant_slug corresponda a un tenant activo
- Asignar automáticamente el rol "docente" al nuevo usuario
- Auto-login post registro: devolver access_token + refresh_token (misma sesión que login)
- Rate limiting para prevenir abuso

**Non-Goals:**
- No se implementa verificación de email
- No se implementa captcha
- No se permite al usuario elegir su rol (siempre "docente")
- No se implementa OAuth/SSO
- No se modifica el flujo de login existente

## Decisions

### 1. Endpoint único en el router auth existente
`POST /api/v1/auth/register` se agrega al `auth_router` existente. Sigue el mismo patrón que login: resuelve tenant por slug, usa `check_rate_limit`, delega a `AuthService`.

**Alternativa descartada**: crear un router separado `registration.py`. No hay razón para aislarlo — es parte del dominio de auth y comparte dependencias.

### 2. Rate limiting con key independiente
Se reusa `check_rate_limit` pero con key `register:{ip}:{email}` (en lugar de la key de login). Esto evita que el rate limit de registro impacte el login y viceversa.

### 3. Asignación de rol post-creación
La creación del usuario y la asignación del rol "docente" ocurren en la misma transacción. Se usa `AsignacionService.create_asignacion` (o se replica inline en AuthService) para crear la asignación con el rol "docente".

### 4. Auto-login reusa AuthService.create_session
Una vez creado el usuario, se llama a `AuthService.create_session(db, user)` que ya existe y maneja la creación del par de tokens + persistencia de la sesión.

### 5. Frontend: feature-scoped dentro de auth
La página de registro vive en `features/auth/pages/register-page.tsx`. Sigue el mismo patrón que `login-page.tsx`: React Hook Form + Zod, shadcn/ui Card, service call a `auth-service.ts`.

## Risks / Trade-offs

- **[Abuso] Sin captcha ni verificación de email, el endpoint es vulnerable a creación masiva de cuentas.** → Mitigación: rate limiting estricto (más restrictivo que login: 3 intentos/60s por IP). En futura iteración agregar email verification y/o captcha.
- **[Rol default "docente"] Cualquier persona registrada obtiene permisos de docente en el tenant.** → Esto es aceptable por diseño: el rol "docente" tiene permisos lectores y de gestión de su propia comisión. No expone datos sensibles de otros tenants ni permite acciones administrativas. En el futuro se puede agregar un paso de aprobación.
- **[Tenant discovery] El endpoint expone qué slugs de tenant existen (un slug inválido devuelve error).** → Esto ya ocurre con login. No es un riesgo nuevo.
