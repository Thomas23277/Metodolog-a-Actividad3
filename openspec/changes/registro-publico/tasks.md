## 1. Backend — Schema

- [ ] 1.1 Add `RegisterRequest` schema to `app/schemas/auth.py` (email, password, nombre, apellido, tenant_slug — all required, password min_length=8)
- [ ] 1.2 Add `RegisterResponse` schema to `app/schemas/auth.py` (access_token, refresh_token, token_type, user: UserInfoResponse)

## 2. Backend — Service

- [ ] 2.1 Add `register` method to `AuthService` in `app/services/auth_service.py`: resolve tenant by slug, validate email uniqueness, hash password, create Usuario, create Asignacion with role "docente", create session (reuse `create_session`), return tokens

## 3. Backend — Router

- [ ] 3.1 Add `POST /api/v1/auth/register` endpoint to `app/api/v1/routers/auth.py`: no auth required, resolve tenant by slug, rate limiting with `register:{ip}:{email}` key, call `AuthService.register`, return 201

## 4. Backend — Seed data

- [ ] 4.1 Verify role "docente" exists in seed data (add if missing in the rbac seed)

## 5. Frontend — Registration page

- [ ] 5.1 Create `features/auth/pages/register-page.tsx` with form (email, password, nombre, apellido, tenant_slug) using React Hook Form + Zod + shadcn/ui
- [ ] 5.2 Add `registerUser` function to `features/auth/services/auth-service.ts`
- [ ] 5.3 Add `/register` route to `App.tsx` (public, lazy-loaded)
- [ ] 5.4 Add "Crear cuenta" link to `login-page.tsx` below the form

## 6. Tests

- [ ] 6.1 Backend: test successful registration returns 201 with tokens
- [ ] 6.2 Backend: test duplicate email returns 409
- [ ] 6.3 Backend: test same email in different tenant succeeds
- [ ] 6.4 Backend: test invalid tenant_slug returns 404
- [ ] 6.5 Backend: test short password returns 422
- [ ] 6.6 Backend: test rate limiting returns 429
- [ ] 6.7 Backend: test user has "docente" role assigned after registration
- [ ] 6.8 Frontend: test registration form renders and validates
- [ ] 6.9 Frontend: test successful registration redirects to dashboard
