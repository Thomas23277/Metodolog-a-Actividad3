## Context

C-03 dejó auth funcional: JWT con user_id y tenant_id en los claims, `get_current_user` que resuelve identidad, y el contexto de tenant vía ContextVar. Pero el JWT lleva `roles: []` vacío porque aún no existe el sistema de permisos.

C-04 construye el RBAC: roles, permisos, la matriz rol×permiso como datos seed, y el guard `require_permission` que cierra el circuito de autorización. Es governance CRÍTICO porque sin esto cualquier usuario autenticado tiene acceso total.

## Goals / Non-Goals

**Goals:**

- Modelos `Rol`, `Permiso`, `RolPermiso` como catálogo administrable.
- Seed de 7 roles + matriz completa de `03_actores_y_roles.md` §3.3.
- `PermissionService` que resuelve permisos efectivos (unión de roles, scope tenant).
- `require_permission(codigo)` → FastAPI dependency, fail-closed 403.
- Soporte para scope `(propio)` (contextual, implementación base).
- Migración 004 con seed data.
- Tests: sin permiso → 403, unión de roles, `(propio)`, catálogo administrable.

**Non-Goals:**

- Asignación de roles a usuarios (→ C-07 con modelo `Asignacion`).
- Vigencia temporal de asignaciones (→ C-07).
- Impersonación (→ C-05).
- Audit logging de decisiones de permisos (→ C-05).
- Frontend de gestión de roles/permisos (→ C-21).

## Decisions

### D1 — Modelos como catálogo administrable (datos, no hardcode)

```python
class Rol(Base):
    __tablename__ = "roles"
    
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    tenant_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("tenants.id"), nullable=False)
    codigo: Mapped[str] = mapped_column(String(50), nullable=False)  # "PROFESOR"
    nombre: Mapped[str] = mapped_column(String(255), nullable=False)  # "Profesor"
    descripcion: Mapped[str | None] = mapped_column(Text, nullable=True)

class Permiso(Base):
    __tablename__ = "permisos"
    
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    codigo: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)  # "calificaciones:importar"
    modulo: Mapped[str] = mapped_column(String(50), nullable=False)  # "calificaciones"
    accion: Mapped[str] = mapped_column(String(50), nullable=False)  # "importar"
    nombre: Mapped[str] = mapped_column(String(255), nullable=False)
    scope_propio: Mapped[bool] = mapped_column(Boolean, default=False)  # True = (propio)

class RolPermiso(Base):
    __tablename__ = "roles_permisos"
    
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    rol_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("roles.id"), nullable=False)
    permiso_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("permisos.id"), nullable=False)
```

`Permiso.codigo` es unique global (no por tenant) porque los permisos son universales. `Rol.codigo` existe por tenant para permitir que un tenant personalice sus roles.

**Alternativa descartada**: hardcodear los permisos en Python como enums. Se descarta porque la KB exige catálogo administrable por tenant.

### D2 — Seed data en la migración

La migración 004 inserta:
1. Los 7 roles base (para tenant_id = el primer tenant, o seed global que luego se copia).
2. Todos los permisos de la matriz §3.3 (~25 permisos).
3. Las relaciones RolPermiso correspondientes.

El seed es **idempotente**: usa `INSERT ... ON CONFLICT DO NOTHING` para no romper en migraciones repetidas.

### D3 — PermissionService con resolución por request

```python
class PermissionService:
    def __init__(self, db: AsyncSession):
        self._db = db
    
    async def get_user_permissions(self, user_id: uuid.UUID) -> set[str]:
        """Devuelve el conjunto de códigos de permiso para un usuario."""
        stmt = (
            select(Permiso.codigo)
            .join(RolPermiso, RolPermiso.permiso_id == Permiso.id)
            .join(Rol, Rol.id == RolPermiso.rol_id)
            .join(Asignacion, Asignacion.rol_id == Rol.id)  # en C-07 se conecta
            .where(Asignacion.usuario_id == user_id)
            .where(Asignacion.tenant_id == get_current_tenant_id())
        )
        result = await self._db.execute(stmt)
        return set(result.scalars().all())
```

En C-04 (sin `Asignacion` todavía), los permisos se resuelven directo desde la tabla `roles_permisos`. Cuando llegue C-07 se agrega el join con `Asignacion`.

### D4 — require_permission como dependency

```python
from fastapi import Depends, HTTPException, status
from app.core.dependencies import get_current_user
from app.models.user import User

class RequirePermission:
    def __init__(self, codigo: str):
        self.codigo = codigo
    
    async def __call__(self, user: User = Depends(get_current_user)) -> None:
        # En C-04 los permisos se resuelven simplified
        # En C-07+ se conecta con Asignacion
        if not await self._user_has_permission(user.id, self.codigo):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN)

# Uso:
# @router.get("/atrasados")
# async def list_atrasados(
#     _: None = Depends(require_permission("atrasados:ver"))
# ):
```

**Fail-closed**: si el permiso no existe en la DB o el usuario no lo tiene → 403. Nunca 200 por defecto.

### D5 — Scope (propio) como verificación adicional

El flag `scope_propio` en `Permiso` indica que el permiso solo aplica sobre datos propios del usuario. El endpoint que use un permiso con `scope_propio=True` debe verificar que `recurso.user_id == current_user.id`.

En C-04 se implementa el flag en el modelo y la verificación base. La lógica concreta de `(propio)` se implementa en cada endpoint cuando se construyen (C-08+).

### D6 — No EntityMixin para catálogos

`Rol`, `Permiso` y `RolPermiso` NO heredan `EntityMixin`. Los catálogos de permisos son globales al sistema (no tienen tenant_id). `Rol` tiene `tenant_id` directamente porque los roles pueden variar por institución.

### D7 — Strict TDD

| Test | Descripción |
|------|-------------|
| Sin permiso → 403 | Usuario sin `calificaciones:importar` → 403 |
| Con permiso → ok | Usuario con el permiso → endpoint ejecuta |
| Unión de roles | Usuario con PROFESOR + COORDINADOR → permisos de ambos |
| Scope propio | Flag scope_propio se persiste correctamente |
| Seed data | Roles y permisos existen después de migración |
| Catálogo admin | CRUD de roles/permisos funciona |

### D8 — Ubicación en el código

```
app/core/permissions.py      ← require_permission dependency
app/services/permission_service.py  ← PermissionService
app/models/role.py           ← Rol, Permiso, RolPermiso
app/schemas/role.py          ← schemas con extra='forbid'
```

## Risks / Trade-offs

- **[Sin modelo Asignacion (C-07), los permisos no tienen usuarios asignados]** → Trade-off: en C-04 la resolución es sobre la matriz rol×permiso directamente. Cuando llegue C-07 se agrega el join. El guard `require_permission` funciona igual — solo que hasta C-07 seedamos un rol al user de test.
- **[Seed data en migración = datos no versionados en el tiempo]** → Trade-off: aceptado. Si la matriz cambia, se crea una nueva migración que actualiza los seeds. Si se requiere editar desde UI, se usa el CRUD admin.
- **[Permisos globales (sin tenant_id) pueden ser demasiado rígidos para multi-tenant]** → Decisión: los permisos son universales porque `calificaciones:importar` significa lo mismo en cualquier tenant. Los roles sí tienen tenant_id para permitir personalización.

## Migration Plan

1. Crear migración 004: `roles`, `permisos`, `roles_permisos` + seed data idempotente.
2. Ejecutar `alembic upgrade head`.
3. Rollback: `alembic downgrade -1`.

## Open Questions

- **¿Seed de permisos se hace con INSERT directo o con fixture de datos?** Decisión: INSERT en la migración con `ON CONFLICT DO NOTHING`. Es el approach más simple y no requiere carga externa.
- **¿Cómo seedamos permisos para tests sin Asignacion?** Decisión: en C-04 los tests usan un helper que inserta directo en `roles_permisos`. Cuando C-07 esté listo, se actualizan los tests para usar `Asignacion`.
