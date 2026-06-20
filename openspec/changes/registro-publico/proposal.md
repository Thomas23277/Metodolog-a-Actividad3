## Why

Actualmente los usuarios solo pueden ingresar a trace si un ADMIN los crea manualmente desde el panel de administración. No existe un flujo de autoregistro. Esto fricciona la adopción: un docente que quiere empezar a usar la plataforma no puede hacerlo sin que un administrador gestione su cuenta. Con registro público, cualquier usuario puede crear su cuenta desde la pantalla de login, acelerando la adopción y reduciendo la carga administrativa.

## What Changes

- **Nuevo endpoint público** `POST /api/v1/auth/register` (sin auth requerido)
- **Nueva página de registro** en frontend con formulario (email, password, nombre, apellido, tenant_slug)
- **Link "Crear cuenta"** en la pantalla de login
- **Auto-login** post registro: devuelve access_token + refresh_token (mismo flujo que login)
- **Default role "docente"** asignado al nuevo usuario (debe existir como seed)
- **Rate limiting** en el endpoint de registro (misma política que login)
- **Validaciones**: email único por tenant, password min 8 chars, tenant_slug debe existir

### Lo que NO incluye

```
✗ Email verification / confirmación de email                  → futuro
✗ Captcha / verificación humana                                → futuro
✗ Registro con OAuth / SSO                                     → futuro
✗ Roles seleccionables por el usuario (siempre "docente")     → por diseño
```

## Capabilities

### New Capabilities

- `public-registration`: registro público de usuarios con auto-login, validación de email único por tenant y asignación de rol default "docente".

### Modified Capabilities

- `user-auth`: se agrega el endpoint `POST /api/v1/auth/register` al router existente de auth.
- `session-management`: el flujo de registro también crea una sesión (mismo `create_session` de AuthService).

## Impact

- **Backend**: nuevo endpoint `POST /api/v1/auth/register` en `app/api/v1/routers/auth.py`, nuevo schema `RegisterRequest`/`RegisterResponse` en `app/schemas/auth.py`, nuevo método `register` en `app/services/auth_service.py`
- **Frontend**: nueva página `RegistrationPage` en `features/auth/pages/`, nueva ruta `/register` en `App.tsx`, link "Crear cuenta" en `login-page.tsx`
- **Seed data**: el rol "docente" debe existir en la tabla `roles` (si no existe, agregarlo al seed)
- **Modelos existentes**: se reusa `Usuario` (ya tiene email, nombre, apellido, password_hash, tenant_id) y `Asignacion` (para asignar rol default)
- **Rate limiting**: se reusa `check_rate_limit` de `app/core/rate_limit.py` con key independiente para registro
- **No rompe nada existente**: es aditivo, no modifica rutas ni comportamientos existentes
- **Governance**: MEDIO — involucra auth (CRÍTICO) pero es un endpoint aditivo que sigue patrones existentes
