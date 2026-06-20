# C-09 — Padrón de Alumnos + Ingesta Moodle

## ¿Por qué?
Corazón del producto: importar alumnos desde Moodle (o archivo manual) para poder analizar su desempeño.

## ¿Qué incluye?
- Modelos VersionPadron + EntradaPadron (versionado: activar nueva versión desactiva la anterior)
- Import de archivo .xlsx/.csv con vista previa
- Integración Moodle Web Services (sync on-demand)
- Vaciar datos de materia
- Audit log PADRON_CARGAR

## Dependencias
- C-07 usuarios-y-asignaciones ✅
