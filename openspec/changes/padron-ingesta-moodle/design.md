# C-09 — Diseño Técnico

## Endpoints
- GET /api/v1/admin/padron/versiones?materia_id=&cohorte_id= → listado de versiones
- GET /api/v1/admin/padron/versiones/{id} → versión con entradas
- POST /api/v1/admin/padron/versiones → crear nueva versión (desactiva anterior)
- POST /api/v1/admin/padron/importar → subir archivo + crear versión
- DELETE /api/v1/admin/padron/vaciar/{materia_id} → F1.5 vaciar datos
- POST /api/v1/admin/padron/sync-moodle → Moodle WS sync on-demand

## Modelos
VersionPadron: id, tenant_id, materia_id, cohorte_id, cargado_por, cargado_at, activa
EntradaPadron: id, version_id, tenant_id, usuario_id (nullable), nombre, apellidos, email (cifrado), comision, regional

## Capas
- models/padron.py
- schemas/padron.py
- services/padron_service.py
- api/v1/routers/padron.py
- integrations/moodle_ws.py
