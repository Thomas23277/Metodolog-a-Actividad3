## Why

C-03 implementó autenticación: sabemos QUIÉN es el usuario y a qué tenant pertenece. Pero no sabemos QUÉ puede hacer. Hoy cualquier usuario autenticado puede llamar cualquier endpoint — no hay control de permisos.

Sin RBAC, el sistema no puede distinguir entre un ALUMNO que quiere ver sus notas y un ADMIN que gestiona toda la estructura académica. Toda la matriz de permisos del dominio (7 roles, 20+ capacidades) está definida en la KB pero no implementada.

C-04 construye el sistema de autorización: roles, permisos finos (`modulo:accion`), la matriz rol×permiso como datos (no hardcodeada), y el guard `require_permission` que protege cada endpoint. Governance **CRÍTICO** porque es la barrera que separa qué puede hacer cada rol.

## What Changes

- **Modelo `Rol`**: catálogo de roles (ALUMNO, TUTOR, PROFESOR, COORDINADOR, NEXO, ADMIN, FINANZAS). Administrable por tenant.
- **Modelo `Permiso`**: catálogo de permisos atómicos (`modulo:accion`). Administrable por tenant.
- **Modelo `RolPermiso`**: matriz rol×permiso (qué permisos tiene cada rol).
- **Seed data**: los 7 roles del dominio + la matriz completa de `03_actores_y_roles.md` §3.3.
- **`PermissionService`**: resuelve permisos efectivos de un usuario = unión de permisos de todos sus roles, acotada por tenant.
- **`require_permission(codigo)`**: FastAPI dependency que verifica permiso antes de ejecutar el endpoint. Fail-closed: sin permiso → 403.
- **Scope `(propio)`**: lógica para permisos contextuales (ej: PROFESOR ve atrasados solo de sus materias).
- **Migración 004**: tablas `roles`, `permisos`, `roles_permisos` + seed de la matriz base.

### Lo que NO incluye C-04

```
✗ Asignación de roles a usuarios     → C-07 (usuarios-y-asignaciones, modelo Asignacion)
✗ Vigencia temporal                  → C-07
✗ Impersonación                      → C-05
✗ Audit log                          → C-05
✗ Frontend de gestión de roles       → C-21
```

## Capabilities

### New Capabilities

- `role-catalog`: catálogo administrable de roles por tenant.
- `permission-catalog`: catálogo administrable de permisos `modulo:accion`.
- `role-permission-matrix`: matriz rol×permiso como datos (no hardcode).
- `permission-resolver`: resuelve permisos efectivos de un usuario (unión de roles, scope tenant).
- `require-permission-guard`: FastAPI dependency `require_permission("modulo:accion")` con fail-closed 403.
- `contextual-scope`: lógica para permisos `(propio)` vs global.

## Impact

- **Nuevos modelos**: `Rol`, `Permiso`, `RolPermiso` — 3 tablas nuevas.
- **Nuevo servicio**: `PermissionService` para resolución de permisos.
- **Nuevo dependency guard**: `require_permission` en `core/permissions.py`.
- **Seed data**: inserción inicial de roles + matriz completa.
- **Migración 004**: roles, permisos, roles_permisos + seed.
- **Modificado**: `core/dependencies.py` (nuevo guard), `core/__init__.py`.
- **Habilita** a C-05 (audit-log), C-06 (estructura académica), C-21 (frontend).
- **No rompe nada existente**: aditivo sobre C-03.
- **Governance**: CRÍTICO — los permisos son la barrera de seguridad del sistema.
