## 1. Excepciones base del dominio (core/exceptions.py)

- [ ] 1.1 Implementar `AppException` base con `message`, `status_code`, `detail`
- [ ] 1.2 Implementar `NotFoundException(entity, id)`
- [ ] 1.3 Implementar `TenantMismatchError` (403)
- [ ] 1.4 Implementar `UnauthorizedError` (401)
- [ ] 1.5 Implementar `ForbiddenError` (403)
- [ ] 1.6 Agregar handler en `app/main.py` lifespan o middleware para capturar `AppException` y responder JSON

## 2. Cifrado AES-256 (core/security.py)

- [ ] 2.1 (RED) Escribir `tests/test_crypto.py`: `Cipher.encrypt("hola")` devuelve string, `Cipher.decrypt(ciphertext)` devuelve "hola" (round-trip)
- [ ] 2.2 (GREEN) Implementar `Cipher` class con `encrypt(plaintext: str) -> str` y `decrypt(ciphertext: str) -> str` usando `cryptography.fernet.Fernet`
- [ ] 2.3 (TRIANGULATE) Agregar casos: texto vacío, texto con caracteres especiales/unicode, datos numéricos como string; verificar que ciphertexts distintos para mismo plaintext (IV diferente)
- [ ] 2.4 Verificar que `Cipher` se instancia con `Settings().ENCRYPTION_KEY` y que falla con key inválida

## 3. Modelo Tenant (models/tenant.py)

- [ ] 3.1 Implementar `Tenant` model: id UUID pk, nombre, slug único global, config JSONB, timestamps (created_at, updated_at, deleted_at)
- [ ] 3.2 Implementar validador de slug: regex `^[a-z0-9]+(?:-[a-z0-9]+)*$`, autogeneración desde nombre (lowercase, spaces → hyphens, strip non-alphanumeric)
- [ ] 3.3 (RED) Test: crear tenant con nombre → slug autogenerado correcto
- [ ] 3.4 (TRIANGULATE) Test: slug colisión → error de integridad; slug manual inválido → error de validación

## 4. EntityMixin base (models/mixins.py)

- [ ] 4.1 Implementar `EntityMixin` abstracto con: id UUID pk default uuid4, tenant_id FK → tenants.id, created_at (server_default now()), updated_at (onupdate now()), deleted_at nullable
- [ ] 4.2 (RED) Test: modelo concreto hereda EntityMixin y tiene todos los campos; created_at se setea solo al crear
- [ ] 4.3 (TRIANGULATE) Test: updated_at cambia al modificar; deleted_at nullable por defecto
- [ ] 4.4 Exportar `Base`, `Tenant` y `EntityMixin` desde `models/__init__.py`

## 5. core/tenancy.py — contexto de tenant

- [ ] 5.1 Implementar `_current_tenant_id: ContextVar[uuid.UUID | None]`
- [ ] 5.2 Implementar `set_current_tenant_id(tenant_id: uuid.UUID)`
- [ ] 5.3 Implementar `get_current_tenant_id() -> uuid.UUID` que raisea `TenantMismatchError` si es None
- [ ] 5.4 (RED) Test: setear tenant_id → get_current_tenant_id() lo devuelve; sin setear → raisea TenantMismatchError
- [ ] 5.5 Agregar fixture en conftest que setea tenant_id automáticamente para tests

## 6. BaseRepository genérico (repositories/base.py)

- [ ] 6.1 Implementar `BaseRepository[T: EntityMixin]` con:
  - `__init__(session, model_class)`
  - `get(id, *, tenant_id=None)` → filtra por tenant_id + deleted_at IS NULL
  - `list(*, tenant_id=None)` → filtra por tenant_id + deleted_at IS NULL
  - `create(obj)` → add + flush + refresh
  - `update(obj)` → flush + refresh
  - `delete(obj)` → soft delete (setea deleted_at)
- [ ] 6.2 (RED) Test `get`: crear objeto en tenant A → get por id en tenant A → lo encuentra; get con otro tenant_id → None
- [ ] 6.3 (RED) Test `list`: crear 2 objetos en tenant A, 1 en tenant B → list(A) devuelve 2 sin incluir B
- [ ] 6.4 (RED) Test soft delete: delete() → get devuelve None; list() no incluye eliminado
- [ ] 6.5 (TRIANGULATE) Test: create setea tenant_id del contexto; create sin tenant_id explícito usa tenant_id del contexto
- [ ] 6.6 (TRIANGULATE) Test: update modifica campos y updated_at cambia

## 7. Schemas Pydantic para Tenant (schemas/tenant.py)

- [ ] 7.1 Implementar `TenantBase` con nombre, slug opcional, config por defecto, `extra='forbid'`
- [ ] 7.2 Implementar `TenantCreate(TenantBase)`
- [ ] 7.3 Implementar `TenantRead(TenantBase)` con id, slug, created_at, updated_at como UUID/datetime
- [ ] 7.4 Implementar `TenantUpdate` con todos los campos opcionales, `extra='forbid'`
- [ ] 7.5 Exportar desde `schemas/__init__.py`

## 8. Migración Alembic 001 — tenants

- [ ] 8.1 Crear `alembic/versions/001_tenants.py` con tabla `tenants` (id UUID pk, nombre, slug único, config JSONB default '{}', created_at, updated_at, deleted_at)
- [ ] 8.2 Verificar que `alembic upgrade head` crea la tabla en la DB de desarrollo
- [ ] 8.3 Verificar que `alembic downgrade -1` elimina la tabla limpiamente

## 9. Suite completa de tests

- [ ] 9.1 Ejecutar `pytest -v` (desde `backend/`) y confirmar que TODOS los tests pasan (incluyendo C-01)
- [ ] 9.2 Verificar cobertura: ≥80% líneas en los archivos nuevos
- [ ] 9.3 Verificar que ningún archivo supera 500 LOC
- [ ] 9.4 Verificar que todos los schemas tienen `extra='forbid'`
