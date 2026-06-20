# Tasks — C-21 Frontend Shell + Auth

## T-1: Scaffold proyecto
- [x] Crear frontend/ con package.json, vite.config.ts, tsconfig, index.html
- [x] Configurar Tailwind CSS v3 + PostCSS
- [x] src/index.css con directivas Tailwind
- [x] src/main.tsx + src/App.tsx base

## T-2: UI primitives
- [x] src/lib/utils.ts (cn)
- [x] src/shared/components/ui/button.tsx (CVA)
- [x] src/shared/components/ui/input.tsx (con error state)
- [x] src/shared/components/ui/label.tsx
- [x] src/shared/components/ui/card.tsx
- [x] src/shared/components/ui/spinner.tsx

## T-3: HTTP Client + Auth Service
- [x] src/shared/services/api.ts (Axios + interceptors + refresh)
- [x] src/features/auth/services/auth-service.ts
- [x] src/features/auth/types/index.ts

## T-4: Auth Context + Provider
- [x] src/features/auth/context/auth-context.tsx
- [x] src/shared/hooks/use-auth.ts

## T-5: Auth pages
- [x] Login page + form (React Hook Form + Zod)
- [x] 2FA verify page
- [x] Forgot password page
- [x] Reset password page

## T-6: Layout + Guard
- [x] AuthGuard component
- [x] AppLayout + Sidebar + Navbar
- [x] Logout flow

## T-7: Routing + Provider wiring
- [x] App.tsx con React Router + lazy routes
- [x] TanStack Query provider
- [x] AuthProvider wrapping the app

## T-8: Build verification
- [x] npm run build sin errores
