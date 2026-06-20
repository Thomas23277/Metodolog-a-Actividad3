import { useEffect } from 'react'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import { Button } from '@/shared/components/ui/button'
import { Input } from '@/shared/components/ui/input'
import { Label } from '@/shared/components/ui/label'
import { Spinner } from '@/shared/components/ui/spinner'
import type { Usuario } from '../types'

const usuarioSchema = z.object({
  email: z.string().email('Email inválido'),
  password: z
    .string()
    .min(8, 'Mínimo 8 caracteres')
    .or(z.literal(''))
    .optional(),
  nombre: z.string().max(255).optional(),
  apellido: z.string().max(255).optional(),
  estado: z.enum(['activo', 'inactivo']),
})

type UsuarioFormData = z.infer<typeof usuarioSchema>

interface UsuariosFormProps {
  usuario?: Usuario | null
  onSubmit: (data: UsuarioFormData) => Promise<void>
  onCancel: () => void
  isPending: boolean
}

export function UsuariosForm({
  usuario,
  onSubmit,
  onCancel,
  isPending,
}: UsuariosFormProps) {
  const isEditing = !!usuario

  const {
    register,
    handleSubmit,
    reset,
    formState: { errors },
  } = useForm<UsuarioFormData>({
    resolver: zodResolver(usuarioSchema),
    defaultValues: {
      email: '',
      password: '',
      nombre: '',
      apellido: '',
      estado: 'activo',
    },
  })

  useEffect(() => {
    if (usuario) {
      reset({
        email: usuario.email,
        password: '',
        nombre: usuario.nombre ?? '',
        apellido: usuario.apellido ?? '',
        estado: usuario.estado as 'activo' | 'inactivo',
      })
    }
  }, [usuario, reset])

  return (
    <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
      <div className="grid grid-cols-2 gap-4">
        <div className="space-y-2">
          <Label htmlFor="email">Email</Label>
          <Input
            id="email"
            type="email"
            placeholder="nombre@institucion.edu"
            error={errors.email?.message}
            {...register('email')}
          />
        </div>

        <div className="space-y-2">
          <Label htmlFor="password">
            {isEditing ? 'Nueva contraseña (opcional)' : 'Contraseña'}
          </Label>
          <Input
            id="password"
            type="password"
            placeholder="••••••••"
            error={errors.password?.message}
            {...register('password')}
          />
        </div>

        <div className="space-y-2">
          <Label htmlFor="nombre">Nombre</Label>
          <Input
            id="nombre"
            placeholder="ej: Juan"
            error={errors.nombre?.message}
            {...register('nombre')}
          />
        </div>

        <div className="space-y-2">
          <Label htmlFor="apellido">Apellido</Label>
          <Input
            id="apellido"
            placeholder="ej: Pérez"
            error={errors.apellido?.message}
            {...register('apellido')}
          />
        </div>
      </div>

      <div className="space-y-2">
        <Label htmlFor="estado">Estado</Label>
        <select
          id="estado"
          className="flex h-10 w-full rounded-md border border-input bg-background px-3 py-2 text-sm ring-offset-background focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2"
          {...register('estado')}
        >
          <option value="activo">Activo</option>
          <option value="inactivo">Inactivo</option>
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
            'Crear usuario'
          )}
        </Button>
      </div>
    </form>
  )
}
