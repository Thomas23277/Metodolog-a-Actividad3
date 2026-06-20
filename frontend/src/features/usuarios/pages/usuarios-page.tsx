import { useState } from 'react'
import { Plus } from 'lucide-react'
import {
  useUsuarios,
  useCreateUsuario,
  useUpdateUsuario,
  useDeleteUsuario,
} from '../hooks/use-usuarios'
import { UsuariosTable } from '../components/usuarios-table'
import { UsuariosForm } from '../components/usuarios-form'
import { DeleteDialog } from '../components/delete-dialog'
import { Button } from '@/shared/components/ui/button'
import type { Usuario } from '../types'

type Mode = 'idle' | 'create' | 'edit' | 'delete'

export function UsuariosPage() {
  const [mode, setMode] = useState<Mode>('idle')
  const [selected, setSelected] = useState<Usuario | null>(null)

  const { data: usuarios = [], isLoading, error } = useUsuarios()
  const createMutation = useCreateUsuario()
  const updateMutation = useUpdateUsuario()
  const deleteMutation = useDeleteUsuario()

  function handleCreate() {
    setSelected(null)
    setMode('create')
  }

  function handleEdit(usuario: Usuario) {
    setSelected(usuario)
    setMode('edit')
  }

  function handleDelete(usuario: Usuario) {
    setSelected(usuario)
    setMode('delete')
  }

  function handleCancel() {
    setSelected(null)
    setMode('idle')
  }

  async function handleFormSubmit(data: {
    email: string
    password?: string
    nombre?: string
    apellido?: string
    estado: 'activo' | 'inactivo'
  }) {
    if (mode === 'edit' && selected) {
      const { password, ...rest } = data
      const payload = password ? { ...rest, password } : rest
      await updateMutation.mutateAsync({ id: selected.id, data: payload })
    } else {
      await createMutation.mutateAsync(data as Required<typeof data>)
    }
    setMode('idle')
    setSelected(null)
  }

  async function handleDeleteConfirm() {
    if (!selected) return
    await deleteMutation.mutateAsync(selected.id)
    setMode('idle')
    setSelected(null)
  }

  const isFormPending = createMutation.isPending || updateMutation.isPending
  const isDeletePending = deleteMutation.isPending

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-2xl font-bold tracking-tight">Usuarios</h2>
          <p className="text-sm text-muted-foreground">
            Gestioná los usuarios de la institución
          </p>
        </div>
        {mode !== 'create' && (
          <Button onClick={handleCreate}>
            <Plus className="mr-2 h-4 w-4" />
            Nuevo usuario
          </Button>
        )}
      </div>

      {/* Create / Edit form */}
      {mode === 'create' && (
        <div className="rounded-lg border p-6">
          <h3 className="mb-4 text-lg font-semibold">Nuevo usuario</h3>
          <UsuariosForm
            onSubmit={handleFormSubmit}
            onCancel={handleCancel}
            isPending={isFormPending}
          />
        </div>
      )}

      {mode === 'edit' && selected && (
        <div className="rounded-lg border p-6">
          <h3 className="mb-4 text-lg font-semibold">
            Editar: {selected.email}
          </h3>
          <UsuariosForm
            usuario={selected}
            onSubmit={handleFormSubmit}
            onCancel={handleCancel}
            isPending={isFormPending}
          />
        </div>
      )}

      {/* Table */}
      <UsuariosTable
        usuarios={usuarios}
        isLoading={isLoading}
        error={error}
        onEdit={handleEdit}
        onDelete={handleDelete}
      />

      {/* Delete confirmation */}
      {mode === 'delete' && selected && (
        <DeleteDialog
          usuario={selected}
          onConfirm={handleDeleteConfirm}
          onCancel={handleCancel}
          isPending={isDeletePending}
        />
      )}
    </div>
  )
}
