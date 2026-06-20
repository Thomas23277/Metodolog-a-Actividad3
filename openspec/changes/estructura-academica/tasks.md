# Tasks — C-06 estructura-academica

## 1. Modelos
- [ ] 1.1 Crear `app/models/carrera.py` — Carrera (EntityMixin, codigo, nombre, estado, UniqueConstraint tenant_id+codigo)
- [ ] 1.2 Crear `app/models/cohorte.py` — Cohorte (EntityMixin, carrera_id FK, nombre, anio, vig_desde, vig_hasta, estado, UniqueConstraint tenant_id+carrera_id+nombre)
- [ ] 1.3 Crear `app/models/materia.py` — Materia (EntityMixin, codigo, nombre, estado, UniqueConstraint tenant_id+codigo)
- [ ] 1.4 Exportar en `app/models/__init__.py`

## 2. Schemas
- [ ] 2.1 Crear `app/schemas/carrera.py` — CarreraCreate, CarreraUpdate, CarreraResponse (extra=forbid)
- [ ] 2.2 Crear `app/schemas/cohorte.py` — CohorteCreate, CohorteUpdate, CohorteResponse
- [ ] 2.3 Crear `app/schemas/materia.py` — MateriaCreate, MateriaUpdate, MateriaResponse
- [ ] 2.4 Exportar en `app/schemas/__init__.py`

## 3. Servicios
- [ ] 3.1 Crear `app/services/carrera_service.py` — CRUD con validación unicidad
- [ ] 3.2 Crear `app/services/cohorte_service.py` — CRUD + validación carrera activa
- [ ] 3.3 Crear `app/services/materia_service.py` — CRUD con validación unicidad

## 4. Routers
- [ ] 4.1 Crear `app/api/v1/routers/carreras.py` — CRUD /api/v1/admin/carreras con require_permission("estructura:gestionar")
- [ ] 4.2 Crear `app/api/v1/routers/cohortes.py` — CRUD /api/v1/admin/cohortes con require_permission("estructura:gestionar")
- [ ] 4.3 Crear `app/api/v1/routers/materias.py` — CRUD /api/v1/admin/materias con require_permission("estructura:gestionar")
- [ ] 4.4 Montar routers en `app/api/v1/__init__.py`

## 5. Migración
- [ ] 5.1 `alembic revision --autogenerate -m "carreras, cohortes, materias"`
- [ ] 5.2 Revisar y corregir si es necesario
- [ ] 5.3 Aplicar: `alembic upgrade head`

## 6. Tests
- [ ] 6.1 CarreraService test: crear, listar, obtener, actualizar, eliminar, unicidad, soft delete
- [ ] 6.2 CohorteService test: crear con carrera activa, rechazar con inactiva, unicidad (tenant, carrera, nombre)
- [ ] 6.3 MateriaService test: crear, listar, obtener, actualizar, eliminar, unicidad
- [ ] 6.4 Aislamiento multi-tenant: mismos datos en tenant A no afectan tenant B
- [ ] 6.5 Endpoints API: status 200/201/403/404

## 7. CHANGES.md
- [ ] 7.1 Marcar C-06 como completado
