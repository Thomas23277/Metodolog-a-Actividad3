## 1. Modelos Rol, Permiso, RolPermiso (models/role.py)

- [ ] 1.1 Implementar `Rol`: id UUID pk, tenant_id FK, codigo, nombre, descripcion
- [ ] 1.2 Implementar `Permiso`: id UUID pk, codigo (unique global), modulo, accion, nombre, scope_propio bool
- [ ] 1.3 Implementar `RolPermiso`: id UUID pk, rol_id FK, permiso_id FK
- [ ] 1.4 Exportar desde `models/__init__.py`
- [ ] 1.5 (RED) Test: crear Rol, Permiso, asociar via RolPermiso, leer asociación
- [ ] 1.6 (TRIANGULATE) Test: unique constraint en Permiso.codigo

## 2. Schemas (schemas/role.py)

- [ ] 2.1 Implementar `RolBase`, `RolCreate`, `RolRead` con `extra='forbid'`
- [ ] 2.2 Implementar `PermisoBase`, `PermisoCreate`, `PermisoRead` con `extra='forbid'`
- [ ] 2.3 Implementar `RolPermisoCreate`, `RolPermisoRead` con `extra='forbid'`

## 3. PermissionService (services/permission_service.py)

- [ ] 3.1 Implementar `PermissionService`:
  - `get_user_permissions(user_id) → set[str]` — resuelve códigos de permiso del usuario
  - `user_has_permission(user_id, codigo) → bool` — check puntual
  - `get_permissions_by_role(rol_id) → set[str]` — permisos de un rol
  - `assign_permission_to_role(rol_id, permiso_id)` — asigna permiso a rol
  - `remove_permission_from_role(rol_id, permiso_id)` — quita permiso
- [ ] 3.2 (RED) Test: usuario con rol PROFESOR tiene `calificaciones:importar`; sin rol → no tiene
- [ ] 3.3 (RED) Test: unión de roles — usuario con PROFESOR + COORDINADOR tiene permisos de ambos
- [ ] 3.4 (TRIANGULATE) Test: permiso no existe en DB → False; scope_propio flag se persiste

## 4. require_permission dependency (core/permissions.py)

- [ ] 4.1 Implementar clase `RequirePermission(codigo)` como FastAPI dependency invocable
- [ ] 4.2 Implementar `require_permission(codigo)` como factory que devuelve `RequirePermission`
- [ ] 4.3 (RED) Test: endpoint protegido con `require_permission("test:accion")` → 403 si no tiene permiso
- [ ] 4.4 (TRIANGULATE) Test: endpoint protegido → 200 si tiene permiso
- [ ] 4.5 (TRIANGULATE) Test: permiso no existe → 403 (fail-closed)

## 5. Migración 004 — roles + seed data

- [ ] 5.1 Crear `alembic/versions/004_roles.py` con tablas `roles`, `permisos`, `roles_permisos`
- [ ] 5.2 Agregar seed de 7 roles (ALUMNO, TUTOR, PROFESOR, COORDINADOR, NEXO, ADMIN, FINANZAS)
- [ ] 5.3 Agregar seed de permisos de la matriz §3.3 (~25 permisos)
- [ ] 5.4 Agregar seed de relaciones RolPermiso según la matriz
- [ ] 5.5 Usar `ON CONFLICT DO NOTHING` para idempotencia
- [ ] 5.6 Ejecutar `alembic upgrade head` y verificar
- [ ] 5.7 Verificar `alembic downgrade -1` limpia

## 6. Suite completa

- [ ] 6.1 Ejecutar `pytest -v` y confirmar TODOS los tests pasan (incluyendo C-01/C-02/C-03)
- [ ] 6.2 Verificar que schemas tienen `extra='forbid'`
- [ ] 6.3 Verificar que ningún archivo supera 500 LOC
