import { useState } from 'react'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import { useLocation, useNavigate } from 'react-router-dom'
import { useAuth } from '@/shared/hooks/use-auth'
import { Button } from '@/shared/components/ui/button'
import { Input } from '@/shared/components/ui/input'
import { Label } from '@/shared/components/ui/label'
import {
  Card,
  CardContent,
  CardDescription,
  CardFooter,
  CardHeader,
  CardTitle,
} from '@/shared/components/ui/card'
import { Spinner } from '@/shared/components/ui/spinner'

const codeSchema = z.object({
  code: z
    .string()
    .length(6, 'El código debe tener 6 dígitos')
    .regex(/^\d+$/, 'Solo números permitidos'),
})

type CodeFormData = z.infer<typeof codeSchema>

interface LocationState {
  preAuthToken?: string
}

export function TwoFAPage() {
  const navigate = useNavigate()
  const location = useLocation()
  const { verify2FA } = useAuth()
  const [serverError, setServerError] = useState<string | null>(null)

  const preAuthToken = (location.state as LocationState)?.preAuthToken

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<CodeFormData>({
    resolver: zodResolver(codeSchema),
    defaultValues: { code: '' },
  })

  async function onSubmit(data: CodeFormData) {
    if (!preAuthToken) {
      setServerError('Sesión expirada. Volvé a iniciar sesión.')
      return
    }
    setServerError(null)
    try {
      await verify2FA(preAuthToken, data.code)
      navigate('/')
    } catch (err: unknown) {
      const message =
        err instanceof Error ? err.message : 'Código inválido o expirado.'
      setServerError(message)
    }
  }

  if (!preAuthToken) {
    return (
      <div className="flex min-h-screen items-center justify-center p-4">
        <Card className="w-full max-w-md">
          <CardHeader>
            <CardTitle>Error</CardTitle>
            <CardDescription>
              No hay una sesión de autenticación activa.
            </CardDescription>
          </CardHeader>
          <CardFooter>
            <Button className="w-full" onClick={() => navigate('/login')}>
              Volver al login
            </Button>
          </CardFooter>
        </Card>
      </div>
    )
  }

  return (
    <div className="flex min-h-screen items-center justify-center bg-gradient-to-br from-slate-100 to-slate-200 p-4">
      <Card className="w-full max-w-md">
        <CardHeader className="text-center">
          <CardTitle>Verificación en dos pasos</CardTitle>
          <CardDescription>
            Ingresá el código de 6 dígitos de tu aplicación de autenticación
          </CardDescription>
        </CardHeader>
        <form onSubmit={handleSubmit(onSubmit)}>
          <CardContent className="space-y-4">
            {serverError && (
              <div className="rounded-md bg-destructive/10 p-3 text-sm text-destructive">
                {serverError}
              </div>
            )}

            <div className="space-y-2">
              <Label htmlFor="code">Código</Label>
              <Input
                id="code"
                placeholder="000000"
                maxLength={6}
                className="text-center text-2xl tracking-widest"
                error={errors.code?.message}
                {...register('code')}
              />
            </div>
          </CardContent>
          <CardFooter className="flex-col gap-2">
            <Button
              type="submit"
              className="w-full"
              disabled={isSubmitting}
            >
              {isSubmitting ? <Spinner size="sm" className="mr-2" /> : null}
              {isSubmitting ? 'Verificando...' : 'Verificar'}
            </Button>
            <Button
              type="button"
              variant="link"
              className="w-full"
              onClick={() => navigate('/login')}
            >
              Volver al login
            </Button>
          </CardFooter>
        </form>
      </Card>
    </div>
  )
}
