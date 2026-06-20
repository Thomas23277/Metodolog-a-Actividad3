## Why

activia-trace tiene el cimiento (C-01) con la app FastAPI arrancando, conexión a DB, health-check y slots reservados. Pero hoy no existe ninguna entidad de dominio, no hay modelo Tenant, no hay aislamiento multi-tenant, no hay cifrado de PII y no hay repositorios genéricos. Sin estos elementos ningún change posterior (C-03 auth, C-04 RBAC, C-06 estructura académica) puede construirse: todo depende de que el modelo base y el aislamiento estén sólidos.

C-02 materializa el **infraestructura de modelo** que todas las entidades del sistema van a heredar: el mixin base con UUID, tenant_id y timestamps, el modelo Tenant como raíz, el repository genérico con scope de tenant obligatorio, el cifrado AES-256 para datos sensibles, y la primera migación de Alembic. Es el segundo ladrillo del cimiento, governance **CRÍTICO** porque cualquier error de diseño acá se propaga a las 22 entidades del sistema.

## What Changes

- **Modelo `Tenant`** con id (UUID), nombre, slug único, configuración (JSONB), timestamps y soft delete.
- **Mixin base `EntityMixin`** con UUID pk, tenant_id FK → Tenant, created_at, updated_at y deleted_at (soft delete). Lo heredan TODOS los modelos.
- **`core/tenancy.py` implementado**: resuelve el tenant_id desde la sesión y provee el middleware/dependency de aislamiento.
- **`core/security.py` parcial**: solo el módulo AES-256 (cifrar/descifrar). JWT y Argon2 quedan para C-03.
- **`core/exceptions.py` implementado**: excepciones base del dominio (`AppException`, `NotFoundException`, `TenantMismatchError`, etc.).
- **Repository genérico `BaseRepository`** con CRUD base que filtra por tenant_id SIEMPRE. Cualquier query sin scope de tenant es imposible por diseño.
- **Esquema Pydantic para Tenant** con `extra='forbid'`.
- **Migración Alembic 001**: creación de tabla `tenants`.
- **Slug de Tenant**: campo único a nivel global, validado como slug URL-safe, generación automática desde el nombre.
- **Tests**: aislamiento multi-tenant (tenant A no ve datos de B), soft delete no borra físicamente, cifrado round-trip AES-256, timestamps se setean automáticamente, repositorio rechaza queries sin tenant.

### Lo que NO incluye C-02

```
✗ Auth / JWT / Argon2id             → C-03
✗ RBAC / permisos finos             → C-04
✗ Modelos de dominio                 → C-06 en adelante
  (Carrera, Materia, Usuario, etc.)
✗ Integración Moodle                → changes de Fase 2
✗ Worker de comunicaciones           → changes de Fase 2
```

## Capabilities

### New Capabilities

- `tenant-model`: modelo Tenant con configuración JSONB, slug único, timestamps y soft delete.
- `entity-mixin`: mixin base declarativo con UUID pk, tenant_id, created_at, updated_at, deleted_at que heredan todos los modelos.
- `tenant-isolation`: middleware/dependency que resuelve el tenant desde la sesión e inyecta el tenant_id actual; los repositorios filtran por tenant por defecto.
- `base-repository`: CRUD genérico con scope de tenant obligatorio, soft delete-aware (filtra `deleted_at IS NULL`, restaura con `unsafe`).
- `aes-256-cipher`: cifrado/descifrado simétrico AES-256 para atributos PII (CBU, DNI, CUIL, email).
- `domain-exceptions`: excepciones base del dominio con código HTTP asociado.
- `alembic-migration-001`: primera migación real: creación de tabla `tenants`.

### Modified Capabilities

- `core/tenancy.py`: de placeholder → implementación completa.
- `core/security.py`: de placeholder → módulo AES-256 implementado (JWT/Argon2 reservados).
- `core/exceptions.py`: de placeholder → excepciones base implementadas.
- `app/models/__init__.py`: de vacío → exporta Base, Tenant y EntityMixin.

## Impact

- **Nuevo código**: `app/models/tenant.py`, `app/models/mixins.py`, `app/repositories/base.py`, `app/schemas/tenant.py`, `app/core/exceptions.py`, `alembic/versions/001_tenants.py`.
- **Modificado**: `app/core/tenancy.py`, `app/core/security.py`, `app/models/__init__.py`, `app/schemas/__init__.py`.
- **Tests**: 4-5 archivos nuevos de test.
- **Dependencias**: AES-256 usa `cryptography` (ya en pyproject.toml o se agrega si no está).
- **Habilita** a C-03 (auth necesita el modelo Tenant para crear usuarios).
- **No hay cambios BREAKING**: C-02 no modifica ninguna ruta ni comportamiento existente.
- **Governance**: CRÍTICO — multi-tenancy es ADR-002, raíz del modelo. Cuidado extremo con el diseño del mixin y el repository.
