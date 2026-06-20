# C-21 — Frontend Shell + Auth

## ¿Por qué?
Sin interfaz de usuario, la plataforma solo se puede operar via API/Swagger. Para que el producto sea demoable y usable, necesita una SPA con login, autenticación y layout base.

## ¿Qué incluye?
- Scaffolding React 18 + TypeScript + Vite + Tailwind CSS
- Cliente HTTP Axios centralizado con interceptor de auth y refresh transparente
- Pantallas: login, 2FA, recuperación de contraseña
- Auth guard que protege rutas según autenticación
- Layout con sidebar y menú adaptado a permisos
- Logout

## ¿Qué NO incluye (va en C-22/23/24)?
- Páginas de dominio (carreras, materias, usuarios, etc.)
- Módulos específicos por rol (docente, coordinación, finanzas)

## Dependencias
- Backend C-03 (auth JWT + 2FA) ✅ completado
- Backend C-04 (RBAC permisos) ✅ completado
