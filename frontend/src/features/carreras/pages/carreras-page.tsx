import { useState } from 'react'
import { Plus } from 'lucide-react'
import { useCarreras, useCreateCarrera, useUpdateCarrera, useDeleteCarrera } from '../hooks/use-carreras'
import { CarrerasTable } from '../components/carreras-table'
import { CarrerasForm } from '../components/carreras-form'
import { DeleteDialog } from '../components/delete-dialog'
import { Button } from '@/shared/components/ui/button'
import type { Carrera } from '../types'

type Mode = 'idle' | 'create' | 'edit' | 'delete'

export function CarrerasPage() {
  const [mode, setMode] = useState<Mode>('idle')
  const [selected, setSelected] = useState<Carrera | null>(null)

  const { data: carreras = [], isLoading, error } = useCarreras()
  const createMutation = useCreateCarrera()
  const updateMutation = useUpdateCarrera()
  const deleteMutation = useDeleteCarrera()

  /* ── Handlers ── */

  function handleCreate() {
    setSelected(null)
    setMode('create')
  }

  function handleEdit(carrera: Carrera) {
    setSelected(carrera)
    setMode('edit')
  }

  function handleDelete(carrera: Carrera) {
    setSelected(carrera)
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
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-2xl font-bold tracking-tight">Carreras</h2>
          <p className="text-sm text-muted-foreground">
            Gestioná las carreras de la institución
          </p>
        </div>
        {mode !== 'create' && (
          <Button onClick={handleCreate}>
            <Plus className="mr-2 h-4 w-4" />
            Nueva carrera
          </Button>
        )}
      </div>

      {/* Create / Edit form */}
      {mode === 'create' && (
        <div className="rounded-lg border p-6">
          <h3 className="mb-4 text-lg font-semibold">Nueva carrera</h3>
          <CarrerasForm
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
          <CarrerasForm
            carrera={selected}
            onSubmit={handleFormSubmit}
            onCancel={handleCancel}
            isPending={isFormPending}
          />
        </div>
      )}

      {/* Table */}
      <CarrerasTable
        carreras={carreras}
        isLoading={isLoading}
        error={error}
        onEdit={handleEdit}
        onDelete={handleDelete}
      />

      {/* Delete confirmation modal */}
      {mode === 'delete' && selected && (
        <DeleteDialog
          carrera={selected}
          onConfirm={handleDeleteConfirm}
          onCancel={handleCancel}
          isPending={isDeletePending}
        />
      )}
    </div>
  )
}
