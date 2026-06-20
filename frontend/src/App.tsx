import { lazy, Suspense } from 'react'
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { AuthProvider } from '@/features/auth/context/auth-context'
import { AuthGuard } from '@/shared/components/layout/auth-guard'
import { AppLayout } from '@/shared/components/layout/app-layout'
import { Spinner } from '@/shared/components/ui/spinner'

/* ── Lazy-loaded auth pages ── */
const LoginPage = lazy(() =>
  import('@/features/auth/pages/login-page').then((m) => ({ default: m.LoginPage })),
)
const TwoFAPage = lazy(() =>
  import('@/features/auth/pages/twofa-page').then((m) => ({ default: m.TwoFAPage })),
)
const ForgotPasswordPage = lazy(() =>
  import('@/features/auth/pages/forgot-password-page').then((m) => ({
    default: m.ForgotPasswordPage,
  })),
)
const ResetPasswordPage = lazy(() =>
  import('@/features/auth/pages/reset-password-page').then((m) => ({
    default: m.ResetPasswordPage,
  })),
)

/* ── Lazy-loaded admin pages ── */
const DashboardPage = lazy(() =>
  import('@/features/dashboard/pages/dashboard-page').then((m) => ({
    default: m.DashboardPage,
  })),
)
const CarrerasPage = lazy(() =>
  import('@/features/carreras/pages/carreras-page').then((m) => ({
    default: m.CarrerasPage,
  })),
)
const MateriasPage = lazy(() =>
  import('@/features/materias/pages/materias-page').then((m) => ({
    default: m.MateriasPage,
  })),
)
const UsuariosPage = lazy(() =>
  import('@/features/usuarios/pages/usuarios-page').then((m) => ({
    default: m.UsuariosPage,
  })),
)

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: 30_000,
      retry: 1,
      refetchOnWindowFocus: false,
    },
  },
})

function PageLoader() {
  return (
    <div className="flex min-h-[60vh] items-center justify-center">
      <Spinner size="lg" />
    </div>
  )
}

export function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <BrowserRouter>
        <AuthProvider>
          <Suspense fallback={<PageLoader />}>
            <Routes>
              {/* Public routes */}
              <Route path="/login" element={<LoginPage />} />
              <Route path="/2fa" element={<TwoFAPage />} />
              <Route path="/forgot-password" element={<ForgotPasswordPage />} />
              <Route path="/reset-password" element={<ResetPasswordPage />} />

              {/* Protected routes */}
              <Route element={<AuthGuard />}>
                <Route element={<AppLayout />}>
                  <Route path="/" element={<DashboardPage />} />

                  {/* Admin routes */}
                  <Route path="/admin/carreras" element={<CarrerasPage />} />
                  <Route path="/admin/materias" element={<MateriasPage />} />
                  <Route path="/admin/usuarios" element={<UsuariosPage />} />
                  <Route path="/admin/*" element={<Navigate to="/" replace />} />
                </Route>
              </Route>

              {/* Catch-all */}
              <Route path="*" element={<Navigate to="/login" replace />} />
            </Routes>
          </Suspense>
        </AuthProvider>
      </BrowserRouter>
    </QueryClientProvider>
  )
}
