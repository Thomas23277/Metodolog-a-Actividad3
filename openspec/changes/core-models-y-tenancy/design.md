## Context

C-01 dejó el esqueleto del backend funcionando: FastAPI arranca, health-check reporta DB up, configuración tipada, logging JSON, OTel, y slots reservados en `core/`. Hoy no hay ni un modelo de dominio — el `Base` declarativo está vacío.

C-02 construye la **capa de infraestructura de modelo** que toda entidad del sistema va a heredar. Esto incluye:

1. El modelo `Tenant` como raíz del multi-tenancy (ADR-002).
2. Un mixin base (`EntityMixin`) con UUID pk, tenant_id, created_at, updated_at, deleted_at.
3. Un repository genérico (`BaseRepository`) con CRUD tenant-scoped.
4. Cifrado AES-256 para atributos PII.
5. Excepciones base del dominio.
6. La migración Alembic 001 que crea la tabla `tenants`.

Este change es governance **CRÍTICO** (ADR-002, multi-tenancy desde el día 0). No se escribe código sin aprobación explícita del usuario — y ya está aprobada.

## Goals / Non-Goals

**Goals:**

- Modelo `Tenant` con id UUID, nombre, slug único, configuración JSONB, timestamps y soft delete.
- `EntityMixin` que heredan todos los modelos: UUID pk, tenant_id FK→Tenant, created_at, updated_at, deleted_at.
- `core/tenancy.py` implementado: contexto de tenant, resolución desde JWT (placeholder hasta C-03).
- `core/security.py` implementado parcial: solo AES-256 encrypt/decrypt.
- `core/exceptions.py` implementado: jerarquía de excepciones base.
- `BaseRepository[T]` genérico con: get, list, create, update, soft_delete — todos con filtro tenant_id obligatorio.
- Schema Pydantic `TenantCreate`/`TenantRead`/`TenantUpdate` con `extra='forbid'`.
- Migración Alembic 001: `tenants` table.
- Tests: aislamiento tenant, soft delete, cifrado round-trip, timestamps, repositorio.

**Non-Goals:**

- JWT, Argon2, 2FA, refresh rotation (→ C-03).
- RBAC, matriz de permisos, `require_permission` (→ C-04).
- `TenantService` con lógica de negocio (→ C-06+ cuando haya casos de uso reales).
- Modelos de dominio: Carrera, Materia, Usuario, etc. (→ C-06 en adelante).
- API pública de Tenant (routers) — no se exponen endpoints en C-02.
- Registro de tenants ni onboarding — es setup manual en esta etapa.

## Decisions

### D1 — EntityMixin como clase base declarativa combinable

Se usa **SQLAlchemy 2.0 declarative mixin** (`MappedAsDataclass` + declarative base). El mixin se define como una clase que declara las columnas comunes y se usa herencia múltiple:

```python
class EntityMixin(Base):
    __abstract__ = True
    
    id: Mapped[uuid.UUID] = mapped_column(
        UUIDType, primary_key=True, default=uuid.uuid4
    )
    tenant_id: Mapped[uuid.UUID] = mapped_column(
        UUIDType, ForeignKey("tenants.id"), nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
    deleted_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    
    @staticmethod
    def _tenant_filter(tenant_id: uuid.UUID) -> ColumnElement[bool]:
        return column("tenant_id") == tenant_id
```

**Alternativa descartada**: decorador `@declared_attr` como en SQLAlchemy 1.x. Se descarta porque `MappedAsDataclass` + mixin con `mapped_column` directo es el patrón moderno de SA 2.0 y no requiere boilerplate.

**Alternativa descartada**: usar `__abstract__ = True` sin mixin y copiar columnas en cada modelo. Se descarta: el mixin garantiza consistencia y evita errores de copia.

### D2 — Soft delete a nivel de repository, no de modelo

El modelo expresa `deleted_at: datetime | None`. El **repository** aplica el filtro `WHERE deleted_at IS NULL` en todos los queries base (get, list). El delete lógico setea `deleted_at = now()`.

Para operaciones que necesiten ver datos eliminados (auditoría, reportes), se expone un flag explícito: `repo.get(..., include_deleted=True)` o un método separado `repo.get_deleted()`.

```python
class BaseRepository[T: EntityMixin]:
    async def get(self, id: uuid.UUID, *, tenant_id: uuid.UUID) -> T | None:
        stmt = select(self._model).where(
            self._model.id == id,
            self._model.tenant_id == tenant_id,
            self._model.deleted_at.is_(None),
        )
        ...

    async def delete(self, id: uuid.UUID, *, tenant_id: uuid.UUID) -> None:
        obj = await self.get(id, tenant_id=tenant_id)
        if obj:
            obj.deleted_at = datetime.now(timezone.utc)
```

**Razón**: mantener el soft delete como regla de negocio sin contaminar el modelo con lógica de repositorio. Clean Architecture: el modelo solo describe datos; la política de visibilidad vive en el repository.

### D3 — Tenant como raíz: slug único global, configuración JSONB

El modelo `Tenant` es especial: NO hereda `EntityMixin` (no tiene tenant_id, es la raíz). Tiene:

- `id`: UUID pk.
- `nombre`: texto, nombre de la institución.
- `slug`: texto, único global, URL-safe (ej: "universidad-nacional-de-lujan"). Se genera automáticamente desde el nombre.
- `config`: JSONB, diccionario con configuración específica del tenant (branding, templates, flags).
- `created_at`, `updated_at`, `deleted_at`: timestamps (inline, sin mixin).

```python
class Tenant(Base):
    __tablename__ = "tenants"
    
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    nombre: Mapped[str] = mapped_column(String(255), nullable=False)
    slug: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    config: Mapped[dict] = mapped_column(JSONB, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
```

El slug se valida con regex `^[a-z0-9]+(?:-[a-z0-9]+)*$` y se genera automáticamente desde `nombre` (lowercase, spaces → hyphens, remove non-alphanumeric).

### D4 — AES-256 en core/security.py (modular, con Fernet)

Se usa **`cryptography.fernet.Fernet`** que implementa AES-256 en modo CBC con HMAC autenticado. Es el estándar de facto para cifrado simétrico en Python.

```python
from cryptography.fernet import Fernet

class Cipher:
    def __init__(self, key: str):
        self._fernet = Fernet(base64.urlsafe_b64encode(key.encode().ljust(32)[:32]))
    
    def encrypt(self, plaintext: str) -> str:
        return self._fernet.encrypt(plaintext.encode()).decode()
    
    def decrypt(self, ciphertext: str) -> str:
        return self._fernet.decrypt(ciphertext.encode()).decode()
```

La `ENCRYPTION_KEY` de Settings se usa como seed. Si tiene 32 chars exactos (validado en C-01), `ljust(32)[:32]` produce una key de 32 bytes → Fernet la codifica a base64 internamente.

**Alternativa descartada**: AES-GCM con `cryptography.hazmat`. Se descarta porque Fernet es más seguro por defecto (incluye HMAC, evita errores de implementación de GCM como nonce reuse).

### D5 — core/tenancy.py con resolución desde JWT (placeholder hasta C-03)

```python
from contextvars import ContextVar

_current_tenant_id: ContextVar[uuid.UUID | None] = ContextVar("current_tenant_id", default=None)


def set_current_tenant_id(tenant_id: uuid.UUID) -> None:
    _current_tenant_id.set(tenant_id)


def get_current_tenant_id() -> uuid.UUID | None:
    return _current_tenant_id.get()
```

Hasta que C-03 implemente JWT, el tenant_id se setea manualmente en tests o desde un placeholder. Pero el **contracto** está definido: `get_current_tenant_id()` es la fuente de verdad.

El middleware/dependency en C-02 es una función placeholder que lee el tenant_id de un header `X-Tenant-ID` solo para desarrollo. **En producción (C-03) se reemplaza por la lectura del JWT.**

### D6 — Excepciones base con código HTTP

```python
class AppException(Exception):
    def __init__(self, message: str, status_code: int = 500, detail: str | None = None):
        self.message = message
        self.status_code = status_code
        self.detail = detail
        super().__init__(message)

class NotFoundException(AppException):
    def __init__(self, entity: str, id: str):
        super().__init__(f"{entity} with id {id} not found", status_code=404)

class TenantMismatchError(AppException):
    def __init__(self):
        super().__init__("Tenant mismatch", status_code=403)

class UnauthorizedError(AppException):
    def __init__(self, message: str = "Not authenticated"):
        super().__init__(message, status_code=401)

class ForbiddenError(AppException):
    def __init__(self, message: str = "Forbidden"):
        super().__init__(message, status_code=403)
```

El middleware de FastAPI captura `AppException` y responde con JSON estructurado (status_code, message, detail). Ya hay un handler en C-01 que maneja HTTPException; extenderlo para AppException es trivial.

### D7 — Schema Tenant con extra='forbid'

```python
class TenantBase(BaseModel):
    model_config = ConfigDict(extra="forbid")
    nombre: str = Field(..., min_length=1, max_length=255)
    slug: str | None = Field(None, pattern=r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
    config: dict = Field(default_factory=dict)

class TenantCreate(TenantBase):
    pass

class TenantRead(TenantBase):
    id: uuid.UUID
    slug: str
    created_at: datetime
    updated_at: datetime

class TenantUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    nombre: str | None = None
    config: dict | None = None
```

### D8 — BaseRepository con Generic y tipo bound

```python
T = TypeVar("T", bound=EntityMixin)

class BaseRepository(Generic[T]):
    def __init__(self, session: AsyncSession, model_class: type[T]):
        self._session = session
        self._model = model_class
    
    async def get(self, id: uuid.UUID, *, tenant_id: uuid.UUID | None = None) -> T | None:
        tid = tenant_id or get_current_tenant_id()
        stmt = select(self._model).where(
            self._model.id == id,
            self._model.tenant_id == tid,
            self._model.deleted_at.is_(None),
        )
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()
    
    async def list(self, *, tenant_id: uuid.UUID | None = None) -> Sequence[T]:
        tid = tenant_id or get_current_tenant_id()
        stmt = select(self._model).where(
            self._model.tenant_id == tid,
            self._model.deleted_at.is_(None),
        )
        result = await self._session.execute(stmt)
        return result.scalars().all()
    
    async def create(self, obj: T) -> T:
        self._session.add(obj)
        await self._session.flush()
        await self._session.refresh(obj)
        return obj
    
    async def update(self, obj: T) -> T:
        await self._session.flush()
        await self._session.refresh(obj)
        return obj
    
    async def delete(self, obj: T) -> None:
        obj.deleted_at = datetime.now(timezone.utc)
```

Key design: `tenant_id` se pasa explícitamente como kwarg **o** se resuelve de `get_current_tenant_id()`. Esto permite tests unitarios sin contexto de tenant (pasan `tenant_id=...`) y código de producción que usa el contexto de la sesión.

### D9 — Strict TDD para todo el comportamiento

Cada funcionalidad sigue RED → GREEN → TRIANGULATE → REFACTOR:

| Feature | RED | GREEN |
|---------|-----|-------|
| Cifrado round-trip | Test: encrypt("hola") → ciphertext; decrypt(ciphertext) → "hola" | Implementar Cipher |
| Soft delete | Test: delete → get devuelve None; get(include_deleted=True) devuelve obj | Implementar delete lógico |
| Aislamiento tenant | Test: crear datos en tenant A, create en tenant B, list(A) no incluye datos de B | Implementar filtro en repo |
| Timestamps automáticos | Test: created_at se setea al crear, updated_at cambia al update | Implementar server_default/onupdate |
| Repository sin tenant | Test: crear repositorio sin tenant_id explícito y sin contexto → falla | Validar en get_current_tenant_id() |

## Risks / Trade-offs

- **[Tenant_id vía ContextVar puede quedar sin setear]** → Mitigación: `get_current_tenant_id()` raisea `TenantMismatchError` si no hay tenant activo. Fail-fast, no falla silenciosa.
- **[Feriado (Fernet) key derivada de ENCRYPTION_KEY puede no ser suficiente para FIPS]** → Trade-off: para MVP es suficiente. Si se requiere compliance FIPS, se migra a AES-GCM con `cryptography.hazmat`.
- **[Slug único global puede colisionar entre tenants con nombres similares]** → Mitigación: se permite slug manual en creación. Si está ocupado, error con sugerencia.
- **[Repository genérico puede ser demasiado rígido para casos complejos]** → Trade-off: el repo base cubre 80% de los CRUDs. Se extiende por composición (no herencia) para queries específicas.
- **[Mixin con FK directa a tenants crea acoplamiento físico]** → Mitigación: es intencional. ADR-002 define tenant_id en toda tabla. Si mañana se requiere DB-per-tenant, el mixin se modifica para omitir tenant_id.
- **[C-03 necesitará cambiar tenancy.py para leer JWT]** → Diseñado: `set_current_tenant_id()` se llama desde el middleware de auth en C-03. C-02 lo deja funcional con `X-Tenant-ID` para dev.

## Migration Plan

1. Crear migración Alembic 001 con `tenants` table.
2. Ejecutar `alembic upgrade head` para crear la tabla en la DB de desarrollo.
3. Los modelos de C-06+ heredarán `EntityMixin` automáticamente — agregarán su migración en ese change.
4. Rollback: `alembic downgrade -1` elimina la tabla `tenants`.

## Open Questions

- **¿Slug autogenerado o manual al crear tenant?** Decisión: slug autogenerado desde nombre, editable en creación. Se implementa generador automático con fallback a slug manual si hay colisión.
- **¿El repositorio debe soportar paginación desde C-02?** Decisión: NO. Se agrega en C-06 cuando haya listados reales. El `list()` base devuelve `Sequence[T]` sin paginar.
- **¿TenantService se necesita en C-02?** Decisión: NO. No hay endpoints públicos de tenant ni lógica de onboarding. El repo se usa directo desde tests y desde C-03+.
