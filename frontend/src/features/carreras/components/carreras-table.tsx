import { Table } from 'lucide-react'
import { Button } from '@/shared/components/ui/button'
import { Spinner } from '@/shared/components/ui/spinner'
import type { Carrera } from '../types'

interface CarrerasTableProps {
  carreras: Carrera[]
  isLoading: boolean
  error: Error | null
  onEdit: (carrera: Carrera) => void
  onDelete: (carrera: Carrera) => void
}

export function CarrerasTable({
  carreras,
  isLoading,
  error,
  onEdit,
  onDelete,
}: CarrerasTableProps) {
  if (isLoading) {
    return (
      <div className="flex items-center justify-center py-12">
        <Spinner size="lg" />
      </div>
    )
  }

  if (error) {
    return (
      <div className="rounded-md bg-destructive/10 p-4 text-sm text-destructive">
        Error al cargar carreras: {error.message}
      </div>
    )
  }

  if (carreras.length === 0) {
    return (
      <div className="flex flex-col items-center gap-2 py-12 text-muted-foreground">
        <Table className="h-12 w-12" />
        <p className="text-lg font-medium">No hay carreras</p>
        <p className="text-sm">Creá la primera carrera para empezar.</p>
      </div>
    )
  }

  return (
    <div className="overflow-x-auto rounded-lg border">
      <table className="w-full text-left text-sm">
        <thead className="bg-muted">
          <tr>
            <th className="px-4 py-3 font-medium">Código</th>
            <th className="px-4 py-3 font-medium">Nombre</th>
            <th className="px-4 py-3 font-medium">Estado</th>
            <th className="px-4 py-3 font-medium">Creada</th>
            <th className="px-4 py-3 text-right font-medium">Acciones</th>
          </tr>
        </thead>
        <tbody className="divide-y">
          {carreras.map((carrera) => (
            <tr key={carrera.id} className="hover:bg-muted/50">
              <td className="px-4 py-3 font-mono text-xs">{carrera.codigo}</td>
              <td className="px-4 py-3">{carrera.nombre}</td>
              <td className="px-4 py-3">
                <span
                  className={`inline-flex rounded-full px-2 py-0.5 text-xs font-medium ${
                    carrera.estado === 'activa'
                      ? 'bg-green-100 text-green-700'
                      : 'bg-gray-100 text-gray-600'
                  }`}
                >
                  {carrera.estado === 'activa' ? 'Activa' : 'Inactiva'}
                </span>
              </td>
              <td className="px-4 py-3 text-muted-foreground">
                {new Date(carrera.created_at).toLocaleDateString('es-AR')}
              </td>
              <td className="px-4 py-3 text-right">
                <Button
                  variant="ghost"
                  size="sm"
                  onClick={() => onEdit(carrera)}
                >
                  Editar
                </Button>
                <Button
                  variant="ghost"
                  size="sm"
                  className="text-destructive hover:text-destructive"
                  onClick={() => onDelete(carrera)}
                >
                  Eliminar
                </Button>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
