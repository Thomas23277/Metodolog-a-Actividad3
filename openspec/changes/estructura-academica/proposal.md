## Why

Tenemos el sistema de autorización funcionando (C-04) pero no hay ni una entidad de dominio académico. No existen carreras, ni cohortes, ni materias. Sin estos modelos ningún change posterior puede existir: C-07 necesita usuarios asociados a carreras/materias, C-09 necesita materias para importar padrones, C-10 necesita materias para calificaciones.

C-06 implementa los 3 modelos base del dominio académico con sus ABM protegidos por RBAC.

## What Changes

- **Modelo `Carrera`**: codigo único por tenant, nombre, estado Activa/Inactiva. Hereda EntityMixin.
- **Modelo `Cohorte`**: asociada a Carrera, nombre único por (tenant, carrera), anio, vig_desde/vig_hasta, estado. Hereda EntityMixin.
- **Modelo `Materia`**: codigo único por tenant, nombre, estado. Hereda EntityMixin.
- **ABM endpoints** protegidos con `require_permission("estructura:gestionar")` (solo ADMIN).
- **Reglas**: carrera inactiva no admite cohortes abiertas; unicidad compuesta por tenant.
- **Migración 005**: tablas carrera, cohorte, materia.

## Capabilities

- `carrera-crud`: ABM de carreras con validación de unicidad y estado
- `cohorte-crud`: ABM de cohortes con validación de carrera activa
- `materia-crud`: ABM de materias con catálogo único por tenant

## Impact

- Governance: MEDIO
- 3 nuevos modelos, 3 routers, 3 schemas, 1 migración
- Habilita a C-07, C-09, C-10, etc.
- Sin cambios BREAKING
