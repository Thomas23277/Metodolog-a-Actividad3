import { Users } from 'lucide-react'
import { Button } from '@/shared/components/ui/button'
import { Spinner } from '@/shared/components/ui/spinner'
import type { Usuario } from '../types'

interface UsuariosTableProps {
  usuarios: Usuario[]
  isLoading: boolean
  error: Error | null
  onEdit: (usuario: Usuario) => void
  onDelete: (usuario: Usuario) => void
}

export function UsuariosTable({
  usuarios,
  isLoading,
  error,
  onEdit,
  onDelete,
}: UsuariosTableProps) {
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
        Error al cargar usuarios: {error.message}
      </div>
    )
  }

  if (usuarios.length === 0) {
    return (
      <div className="flex flex-col items-center gap-2 py-12 text-muted-foreground">
        <Users className="h-12 w-12" />
        <p className="text-lg font-medium">No hay usuarios</p>
        <p className="text-sm">Creá el primer usuario para empezar.</p>
      </div>
    )
  }

  return (
    <div className="overflow-x-auto rounded-lg border">
      <table className="w-full text-left text-sm">
        <thead className="bg-muted">
          <tr>
            <th className="px-4 py-3 font-medium">Email</th>
            <th className="px-4 py-3 font-medium">Nombre</th>
            <th className="px-4 py-3 font-medium">Apellido</th>
            <th className="px-4 py-3 font-medium">Legajo</th>
            <th className="px-4 py-3 font-medium">Estado</th>
            <th className="px-4 py-3 font-medium">Creado</th>
            <th className="px-4 py-3 text-right font-medium">Acciones</th>
          </tr>
        </thead>
        <tbody className="divide-y">
          {usuarios.map((usuario) => (
            <tr key={usuario.id} className="hover:bg-muted/50">
              <td className="px-4 py-3 font-mono text-xs">{usuario.email}</td>
              <td className="px-4 py-3">{usuario.nombre ?? '—'}</td>
              <td className="px-4 py-3">{usuario.apellido ?? '—'}</td>
              <td className="px-4 py-3 text-muted-foreground">
                {usuario.legajo ?? '—'}
              </td>
              <td className="px-4 py-3">
                <span
                  className={`inline-flex rounded-full px-2 py-0.5 text-xs font-medium ${
                    usuario.estado === 'activo'
                      ? 'bg-green-100 text-green-700'
                      : 'bg-gray-100 text-gray-600'
                  }`}
                >
                  {usuario.estado === 'activo' ? 'Activo' : 'Inactivo'}
                </span>
              </td>
              <td className="px-4 py-3 text-muted-foreground">
                {new Date(usuario.created_at).toLocaleDateString('es-AR')}
              </td>
              <td className="px-4 py-3 text-right">
                <Button
                  variant="ghost"
                  size="sm"
                  onClick={() => onEdit(usuario)}
                >
                  Editar
                </Button>
                <Button
                  variant="ghost"
                  size="sm"
                  className="text-destructive hover:text-destructive"
                  onClick={() => onDelete(usuario)}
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
