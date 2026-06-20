import { Button } from '@/shared/components/ui/button'
import { Spinner } from '@/shared/components/ui/spinner'
import type { Usuario } from '../types'

interface DeleteDialogProps {
  usuario: Usuario
  onConfirm: () => void
  onCancel: () => void
  isPending: boolean
}

export function DeleteDialog({
  usuario,
  onConfirm,
  onCancel,
  isPending,
}: DeleteDialogProps) {
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50">
      <div className="w-full max-w-md rounded-lg border bg-card p-6 shadow-lg">
        <h3 className="mb-2 text-lg font-semibold">Eliminar usuario</h3>
        <p className="mb-1 text-sm text-muted-foreground">
          Vas a eliminar el usuario:
        </p>
        <p className="mb-4 font-medium">
          {usuario.email}
          {usuario.nombre ? ` — ${usuario.nombre}` : ''}
          {usuario.apellido ? ` ${usuario.apellido}` : ''}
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
