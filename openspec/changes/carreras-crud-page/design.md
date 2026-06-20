# C-22 — Diseño Técnico

## Endpoints a consumir
- GET /api/v1/admin/carreras/ → CarreraResponse[]
- POST /api/v1/admin/carreras/ → CarreraResponse (201)
- PUT /api/v1/admin/carreras/{id} → CarreraResponse
- DELETE /api/v1/admin/carreras/{id} → 204

## Tipos (CarreraResponse)
- id: UUID (string)
- tenant_id: UUID
- codigo: string
- nombre: string
- estado: "activa" | "inactiva"
- created_at: datetime
- updated_at: datetime

## Estructura
src/features/carreras/
├── types/index.ts
├── services/carreras-service.ts
├── hooks/use-carreras.ts          ← TanStack Query
├── components/
│   ├── carreras-table.tsx
│   ├── carreras-form.tsx           ← React Hook Form + Zod
│   └── delete-dialog.tsx
└── pages/carreras-page.tsx

## UX
- Tabla responsive con columnas: Código, Nombre, Estado, Acciones
- Botón "Nueva carrera" arriba a la derecha
- Modal de formulario para crear/editar
- Diálogo de confirmación para eliminar
- Estados skeleton/loading, empty state, error toast
- Al crear/editar/eliminar → invalidar query → refetch automático
