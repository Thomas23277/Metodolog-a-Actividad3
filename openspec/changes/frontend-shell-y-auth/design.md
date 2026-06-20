# C-21 — Diseño Técnico

## Stack
- React 18 + TypeScript (strict)
- Vite 5 (bundler)
- Tailwind CSS v3 + PostCSS
- React Router v6 (lazy routes)
- Axios (cliente HTTP)
- TanStack Query v5 (server state)
- React Hook Form + Zod (forms)
- class-variance-authority + clsx + tailwind-merge (cn utility)
- lucide-react (íconos)

## Estructura de directorios

frontend/
├── index.html
├── package.json
├── vite.config.ts
├── tsconfig.json
├── tsconfig.app.json
├── tsconfig.node.json
├── tailwind.config.js
├── postcss.config.js
├── src/
│   ├── main.tsx                    # Entry point
│   ├── App.tsx                     # Router + providers
│   ├── index.css                   # Tailwind directives
│   ├── lib/
│   │   └── utils.ts                # cn() utility
│   ├── shared/
│   │   ├── services/
│   │   │   └── api.ts              # Axios instance + interceptors
│   │   ├── components/
│   │   │   ├── ui/
│   │   │   │   ├── button.tsx
│   │   │   │   ├── input.tsx
│   │   │   │   ├── label.tsx
│   │   │   │   ├── card.tsx
│   │   │   │   └── spinner.tsx
│   │   │   ├── layout/
│   │   │   │   ├── app-layout.tsx
│   │   │   │   ├── sidebar.tsx
│   │   │   │   ├── navbar.tsx
│   │   │   │   └── auth-guard.tsx
│   │   │   └── theme-provider.tsx
│   │   └── hooks/
│   │       └── use-auth.ts
│   ├── features/
│   │   └── auth/
│   │       ├── types/
│   │       │   └── index.ts
│   │       ├── services/
│   │       │   └── auth-service.ts
│   │       ├── context/
│   │       │   └── auth-context.tsx
│   │       └── pages/
│   │           ├── login-page.tsx
│   │           ├── login-form.tsx
│   │           ├── twofa-page.tsx
│   │           ├── forgot-password-page.tsx
│   │           └── reset-password-page.tsx
│   └── vite-env.d.ts

## Flujo de autenticación

1. Usuario ingresa email + password → POST /api/v1/auth/login
2. Backend responde:
   a. 200 con access_token + refresh_token (sin 2FA)
   b. 200 con requires_2fa=true + pre_auth_token (con 2FA)
3. Sin 2FA: guardar tokens, redirigir a dashboard
4. Con 2FA: mostrar pantalla de código TOTP, enviar pre_auth_token + code
   a. POST /api/v1/auth/2fa/verify → recibe tokens → guardar → dashboard
5. Refresh transparente: interceptor captura 401, intenta refresh, si falla → logout

## Rutas
- /login → LoginPage
- /2fa → TwoFAPage
- /forgot-password → ForgotPasswordPage
- /reset-password → ResetPasswordPage
- / → AppLayout (protegida, redirect a /login si no auth)
- /admin/* → futuro (protegida con permisos)
- * → NotFound redirect

## Auth Guard
- Componente que envuelve rutas protegidas
- Si no hay token → redirect a /login
- Si hay token pero expiró → intenta refresh
- Si refresh falla → redirect a /login

## Diseño visual
- Sidebar izquierda fija (dark primary)
- Navbar superior con info del usuario + logout
- Área principal con padding
- Cards para formularios de login/auth
- Responsive: sidebar colapsa en mobile
