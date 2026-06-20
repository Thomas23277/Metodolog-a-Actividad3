import { GraduationCap, BookOpen, Users } from 'lucide-react'
import { useCarreras } from '@/features/carreras/hooks/use-carreras'
import { useMaterias } from '@/features/materias/hooks/use-materias'
import { useUsuarios } from '@/features/usuarios/hooks/use-usuarios'
import { Spinner } from '@/shared/components/ui/spinner'

function StatCard({
  icon: Icon,
  label,
  value,
  loading,
}: {
  icon: React.ComponentType<{ className?: string }>
  label: string
  value: number | string
  loading?: boolean
}) {
  return (
    <div className="flex items-center gap-4 rounded-lg border bg-card p-6 shadow-sm">
      <div className="flex h-12 w-12 items-center justify-center rounded-full bg-primary/10">
        <Icon className="h-6 w-6 text-primary" />
      </div>
      <div>
        <p className="text-sm text-muted-foreground">{label}</p>
        {loading ? (
          <Spinner size="sm" className="mt-1" />
        ) : (
          <p className="text-2xl font-bold">{value}</p>
        )}
      </div>
    </div>
  )
}

export function DashboardPage() {
  const { data: carreras, isLoading: loadingCarreras } = useCarreras()
  const { data: materias, isLoading: loadingMaterias } = useMaterias()
  const { data: usuarios, isLoading: loadingUsuarios } = useUsuarios()

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-3xl font-bold tracking-tight">Bienvenido</h2>
        <p className="text-muted-foreground">
          Panel de control de activia-trace
        </p>
      </div>

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        <StatCard
          icon={GraduationCap}
          label="Carreras"
          value={carreras?.length ?? 0}
          loading={loadingCarreras}
        />
        <StatCard
          icon={BookOpen}
          label="Materias"
          value={materias?.length ?? 0}
          loading={loadingMaterias}
        />
        <StatCard
          icon={Users}
          label="Usuarios"
          value={usuarios?.length ?? 0}
          loading={loadingUsuarios}
        />
      </div>
    </div>
  )
}
