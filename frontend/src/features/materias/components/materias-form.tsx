import { useEffect } from 'react'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import { Button } from '@/shared/components/ui/button'
import { Input } from '@/shared/components/ui/input'
import { Label } from '@/shared/components/ui/label'
import { Spinner } from '@/shared/components/ui/spinner'
import type { Materia } from '../types'

const materiaSchema = z.object({
  codigo: z
    .string()
    .min(1, 'Código requerido')
    .max(50, 'Máximo 50 caracteres'),
  nombre: z
    .string()
    .min(1, 'Nombre requerido')
    .max(255, 'Máximo 255 caracteres'),
  estado: z.enum(['activa', 'inactiva']),
})

type MateriaFormData = z.infer<typeof materiaSchema>

interface MateriasFormProps {
  materia?: Materia | null
  onSubmit: (data: MateriaFormData) => Promise<void>
  onCancel: () => void
  isPending: boolean
}

export function MateriasForm({
  materia,
  onSubmit,
  onCancel,
  isPending,
}: MateriasFormProps) {
  const isEditing = !!materia

  const {
    register,
    handleSubmit,
    reset,
    formState: { errors },
  } = useForm<MateriaFormData>({
    resolver: zodResolver(materiaSchema),
    defaultValues: {
      codigo: '',
      nombre: '',
      estado: 'activa',
    },
  })

  useEffect(() => {
    if (materia) {
      reset({
        codigo: materia.codigo,
        nombre: materia.nombre,
        estado: materia.estado,
      })
    }
  }, [materia, reset])

  return (
    <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
      <div className="space-y-2">
        <Label htmlFor="codigo">Código</Label>
        <Input
          id="codigo"
          placeholder="ej: MAT101"
          error={errors.codigo?.message}
          {...register('codigo')}
        />
      </div>

      <div className="space-y-2">
        <Label htmlFor="nombre">Nombre</Label>
        <Input
          id="nombre"
          placeholder="ej: Matemática I"
          error={errors.nombre?.message}
          {...register('nombre')}
        />
      </div>

      <div className="space-y-2">
        <Label htmlFor="estado">Estado</Label>
        <select
          id="estado"
          className="flex h-10 w-full rounded-md border border-input bg-background px-3 py-2 text-sm ring-offset-background focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2"
          {...register('estado')}
        >
          <option value="activa">Activa</option>
          <option value="inactiva">Inactiva</option>
        </select>
        {errors.estado && (
          <p className="text-xs text-destructive">{errors.estado.message}</p>
        )}
      </div>

      <div className="flex justify-end gap-2 pt-2">
        <Button
          type="button"
          variant="outline"
          onClick={onCancel}
          disabled={isPending}
        >
          Cancelar
        </Button>
        <Button type="submit" disabled={isPending}>
          {isPending ? (
            <>
              <Spinner size="sm" className="mr-2" />
              {isEditing ? 'Guardando...' : 'Creando...'}
            </>
          ) : isEditing ? (
            'Guardar cambios'
          ) : (
            'Crear materia'
          )}
        </Button>
      </div>
    </form>
  )
}
