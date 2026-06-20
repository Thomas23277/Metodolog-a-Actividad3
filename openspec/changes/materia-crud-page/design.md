# C-23 — Diseño Técnico

## Endpoints
- GET /api/v1/admin/materias/ → MateriaResponse[]
- POST /api/v1/admin/materias/ → MateriaResponse (201)
- PUT /api/v1/admin/materias/{id} → MateriaResponse
- DELETE /api/v1/admin/materias/{id} → 204

## Tipos (MateriaResponse)
- id: UUID, tenant_id: UUID, codigo, nombre, estado, created_at, updated_at

## Estructura (mismo patrón que carreras)
src/features/materias/
├── types/index.ts
├── services/materias-service.ts
├── hooks/use-materias.ts
├── components/
│   ├── materias-table.tsx
│   ├── materias-form.tsx
│   └── delete-dialog.tsx
└── pages/materias-page.tsx
