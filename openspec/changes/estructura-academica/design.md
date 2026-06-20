## Context

C-04 dejó RBAC funcionando con `require_permission`. C-05 (audit-log) y C-07 (usuarios) son los siguientes en el plan pero ambos dependen de tener entidades de dominio. C-06 crea las 3 entidades base: Carrera, Cohorte, Materia.

## Goals / Non-Goals

**Goals:**
- Modelos Carrera, Cohorte, Materia con EntityMixin (UUID, tenant_id, timestamps, soft delete)
- CRUD admin para cada uno con `require_permission("estructura:gestionar")`
- Validaciones de unicidad compuesta con tenant_id
- Regla: carrera inactiva → no cohortes abiertas
- Migración 005

**Non-Goals:**
- Dictado (instancia materia×carrera×cohorte) → ADR-006, se implementa con Asignacion en C-07+
- Frontend → C-24
- Reglas de negocio avanzadas (carrera inactiva no admite nuevas inscripciones → solo validación de cohortes)

## Decisions

### D1 — Modelos heredan EntityMixin

```python
class Carrera(EntityMixin):
    __tablename__ = "carreras"
    codigo: Mapped[str] = mapped_column(String(20), nullable=False)
    nombre: Mapped[str] = mapped_column(String(255), nullable=False)
    estado: Mapped[str] = mapped_column(String(20), default="activa")
    __table_args__ = (UniqueConstraint("tenant_id", "codigo"),)
```

### D2 — Estado como string, no enum

Usamos `str` con validación Pydantic (`Literal["activa", "inactiva"]`) para flexibilidad. Si en el futuro hay más estados no requiere migration.

### D3 — Servicio con validación de negocio

```python
class CarreraService:
    async def crear(self, data) -> Carrera: ...
    async def listar(self) -> Sequence[Carrera]: ...
    async def obtener(self, id) -> Carrera: ...
    async def actualizar(self, id, data) -> Carrera: ...
    async def eliminar(self, id) -> None:  # soft delete
```

### D4 — CohorteService valida carrera activa

```python
async def crear(self, data) -> Cohorte:
    carrera = await self._carrera_service.obtener(data.carrera_id)
    if carrera.estado != "activa":
        raise AppException("Carrera inactiva no admite cohortes", 400)
```

## Risks / Trade-offs

- Sin Dictado (C-07+) las materias no están asociadas a carreras/cohortes. Trade-off aceptado: se implementa en C-07.
