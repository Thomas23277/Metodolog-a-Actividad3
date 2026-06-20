import { useState } from 'react'
import { Plus } from 'lucide-react'
import { useMaterias, useCreateMateria, useUpdateMateria, useDeleteMateria } from '../hooks/use-materias'
import { MateriasTable } from '../components/materias-table'
import { MateriasForm } from '../components/materias-form'
import { DeleteDialog } from '../components/delete-dialog'
import { Button } from '@/shared/components/ui/button'
import type { Materia } from '../types'

type Mode = 'idle' | 'create' | 'edit' | 'delete'

export function MateriasPage() {
  const [mode, setMode] = useState<Mode>('idle')
  const [selected, setSelected] = useState<Materia | null>(null)

  const { data: materias = [], isLoading, error } = useMaterias()
  const createMutation = useCreateMateria()
  const updateMutation = useUpdateMateria()
  const deleteMutation = useDeleteMateria()

  function handleCreate() {
    setSelected(null)
    setMode('create')
  }

  function handleEdit(materia: Materia) {
    setSelected(materia)
    setMode('edit')
  }

  function handleDelete(materia: Materia) {
    setSelected(materia)
    setMode('delete')
  }

  function handleCancel() {
    setSelected(null)
    setMode('idle')
  }

  async function handleFormSubmit(data: { codigo: string; nombre: string; estado: 'activa' | 'inactiva' }) {
    if (mode === 'edit' && selected) {
      await updateMutation.mutateAsync({ id: selected.id, data })
    } else {
      await createMutation.mutateAsync(data)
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
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-2xl font-bold tracking-tight">Materias</h2>
          <p className="text-sm text-muted-foreground">
            Gestioná las materias de la institución
          </p>
        </div>
        {mode !== 'create' && (
          <Button onClick={handleCreate}>
            <Plus className="mr-2 h-4 w-4" />
            Nueva materia
          </Button>
        )}
      </div>

      {mode === 'create' && (
        <div className="rounded-lg border p-6">
          <h3 className="mb-4 text-lg font-semibold">Nueva materia</h3>
          <MateriasForm
            onSubmit={handleFormSubmit}
            onCancel={handleCancel}
            isPending={isFormPending}
          />
        </div>
      )}

      {mode === 'edit' && selected && (
        <div className="rounded-lg border p-6">
          <h3 className="mb-4 text-lg font-semibold">
            Editar: {selected.codigo}
          </h3>
          <MateriasForm
            materia={selected}
            onSubmit={handleFormSubmit}
            onCancel={handleCancel}
            isPending={isFormPending}
          />
        </div>
      )}

      <MateriasTable
        materias={materias}
        isLoading={isLoading}
        error={error}
        onEdit={handleEdit}
        onDelete={handleDelete}
      />

      {mode === 'delete' && selected && (
        <DeleteDialog
          materia={selected}
          onConfirm={handleDeleteConfirm}
          onCancel={handleCancel}
          isPending={isDeletePending}
        />
      )}
    </div>
  )
}
