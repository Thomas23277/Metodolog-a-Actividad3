# Tasks — C-07 usuarios-y-asignaciones

## 1. Modelos
- [ ] 1.1 Crear `app/models/usuario.py` — Usuario con PII cifrada, reemplaza User
- [ ] 1.2 Crear `app/models/asignacion.py` — Asignacion con FK contextuales
- [ ] 1.3 Exportar en `app/models/__init__.py`, remover User

## 2. Schemas
- [ ] 2.1 `app/schemas/usuario.py` — UsuarioCreate, UsuarioUpdate, UsuarioResponse (PII NO en list)
- [ ] 2.2 `app/schemas/asignacion.py` — AsignacionCreate, AsignacionUpdate, AsignacionResponse
- [ ] 2.3 Exportar en `app/schemas/__init__.py`

## 3. Servicios
- [ ] 3.1 `app/services/usuario_service.py` — CRUD con cifrado/descifrado PII, unique email
- [ ] 3.2 `app/services/asignacion_service.py` — CRUD con validación vigencia

## 4. Routers
- [ ] 4.1 `app/api/v1/routers/usuarios.py` — CRUD /api/v1/admin/usuarios (permiso: usuarios:gestionar)
- [ ] 4.2 `app/api/v1/routers/asignaciones.py` — CRUD /api/v1/admin/asignaciones (permiso: equipos:asignar)
- [ ] 4.3 Wiring en main.py

## 5. Actualizar referencias existentes
- [ ] 5.1 `app/core/dependencies.py` — get_current_user → Usuario
- [ ] 5.2 `app/services/auth_service.py` — User → Usuario
- [ ] 5.3 `app/services/permission_service.py` — User → Usuario, implementar filtro por asignaciones activas
- [ ] 5.4 `app/api/v1/routers/auth.py` — User → Usuario

## 6. Migración
- [ ] 6.1 Actualizar alembic/env.py
- [ ] 6.2 Generar migración 006 (create usuarios, migrate data, drop users, create asignaciones)
- [ ] 6.3 Aplicar

## 7. Tests
- [ ] 7.1 UsuarioService: CRUD, unicidad email, PII cifrada no expuesta, multi-tenant
- [ ] 7.2 AsignacionService: CRUD, vigencia, multi-rol, responsable jerárquico
- [ ] 7.3 Endpoints: 200/201/403/404
- [ ] 7.4 AuthService sigue funcionando con Usuario

## 8. CHANGES.md
- [ ] 8.1 Marcar C-07 como completado
