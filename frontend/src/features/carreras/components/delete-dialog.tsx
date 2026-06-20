import { Button } from '@/shared/components/ui/button'
import { Spinner } from '@/shared/components/ui/spinner'
import type { Carrera } from '../types'

interface DeleteDialogProps {
  carrera: Carrera
  onConfirm: () => void
  onCancel: () => void
  isPending: boolean
}

export function DeleteDialog({
  carrera,
  onConfirm,
  onCancel,
  isPending,
}: DeleteDialogProps) {
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50">
      <div className="w-full max-w-md rounded-lg border bg-card p-6 shadow-lg">
        <h3 className="mb-2 text-lg font-semibold">Eliminar carrera</h3>
        <p className="mb-1 text-sm text-muted-foreground">
          Vas a eliminar la carrera:
        </p>
        <p className="mb-4 font-medium">
          {carrera.codigo} — {carrera.nombre}
        </p>
        <p className="mb-6 text-sm text-destructive">
          Esta acción no se puede deshacer.
        </p>

        <div className="flex justify-end gap-2">
          <Button
            type="button"
            variant="outline"
            onClick={onCancel}
            disabled={isPending}
          >
            Cancelar
          </Button>
          <Button
            type="button"
            variant="destructive"
            onClick={onConfirm}
            disabled={isPending}
          >
            {isPending ? (
              <>
                <Spinner size="sm" className="mr-2" />
                Eliminando...
              </>
            ) : (
              'Eliminar'
            )}
          </Button>
        </div>
      </div>
    </div>
  )
}
