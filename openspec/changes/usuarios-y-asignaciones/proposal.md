## Why

C-06 dejó Carrera, Cohorte y Materia pero no hay usuarios reales (el `User` de C-03 es solo identidad para auth). Necesitamos el modelo completo de identidad con PII cifrada y el modelo de asignación que vincule usuarios con roles y contexto académico. Sin C-07 no se puede implementar nada de lógica de dominio: importar padrones (C-09), calificaciones (C-10), equipos docentes (C-11), etc.

## What Changes

- **Modelo `Usuario`**: reemplaza/expande al `User` actual. Agrega PII cifrada (dni, cuil, cbu, alias_cbu), legajo, datos bancarios, estado.
- **Modelo `Asignacion`**: vincula Usuario ↔ Rol ↔ contexto académico (materia, carrera, cohorte, comisiones) con vigencia temporal y responsable jerárquico.
- **ABM Usuarios** protegido con `require_permission("usuarios:gestionar")`.
- **CRUD Asignaciones** protegido con `require_permission("equipos:asignar")`.
- **PII cifrada AES-256** usando `Cipher` existente; no expuesta en logs ni respuestas.
- **Migración 006**: tablas usuario (expandida) y asignacion.

## Capabilities

- `identity-management`: ABM de usuarios con PII cifrada
- `assignment-management`: CRUD de asignaciones con vigencia y jerarquía

## Impact

- Governance: CRITICAL (PII + core auth)
- BREAKING: reemplaza el modelo `User` de C-03 (requiere migración de datos)
- Habilita a C-09, C-10, C-11, C-12, etc.
