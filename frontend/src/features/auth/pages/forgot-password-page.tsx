import { useState } from 'react'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import { Link } from 'react-router-dom'
import { authService } from '../services/auth-service'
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
import { CheckCircle } from 'lucide-react'

const emailSchema = z.object({
  email: z.string().email('Email inválido'),
})

type EmailFormData = z.infer<typeof emailSchema>

export function ForgotPasswordPage() {
  const [sent, setSent] = useState(false)
  const [serverError, setServerError] = useState<string | null>(null)

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<EmailFormData>({
    resolver: zodResolver(emailSchema),
    defaultValues: { email: '' },
  })

  async function onSubmit(data: EmailFormData) {
    setServerError(null)
    try {
      await authService.forgotPassword({ email: data.email })
      setSent(true)
    } catch (err: unknown) {
      const message =
        err instanceof Error
          ? err.message
          : 'Error al enviar el correo. Intentá de nuevo.'
      setServerError(message)
    }
  }

  if (sent) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-gradient-to-br from-slate-100 to-slate-200 p-4">
        <Card className="w-full max-w-md">
          <CardContent className="pt-6 text-center">
            <CheckCircle className="mx-auto mb-4 h-12 w-12 text-green-600" />
            <h2 className="mb-2 text-xl font-semibold">Correo enviado</h2>
            <p className="mb-4 text-sm text-muted-foreground">
              Si existe una cuenta con ese email, vas a recibir instrucciones
              para restablecer tu contraseña.
            </p>
            <Button className="w-full" onClick={() => window.location.href = '/login'}>
              Volver al login
            </Button>
          </CardContent>
        </Card>
      </div>
    )
  }

  return (
    <div className="flex min-h-screen items-center justify-center bg-gradient-to-br from-slate-100 to-slate-200 p-4">
      <Card className="w-full max-w-md">
        <CardHeader className="text-center">
          <CardTitle>Recuperar contraseña</CardTitle>
          <CardDescription>
            Te enviaremos un link para restablecer tu contraseña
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
              <Label htmlFor="email">Email</Label>
              <Input
                id="email"
                type="email"
                placeholder="nombre@institucion.edu"
                error={errors.email?.message}
                {...register('email')}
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
              {isSubmitting ? 'Enviando...' : 'Enviar instrucciones'}
            </Button>
            <Link
              to="/login"
              className="w-full text-center text-sm text-primary hover:underline"
            >
              Volver al login
            </Link>
          </CardFooter>
        </form>
      </Card>
    </div>
  )
}
