import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { usuariosService } from '../services/usuarios-service'
import type { UsuarioCreate, UsuarioUpdate } from '../types'

const USUARIOS_KEY = ['usuarios'] as const

export function useUsuarios() {
  return useQuery({
    queryKey: USUARIOS_KEY,
    queryFn: async () => {
      const { data } = await usuariosService.list()
      return data
    },
  })
}

export function useCreateUsuario() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: (payload: UsuarioCreate) => usuariosService.create(payload),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: USUARIOS_KEY })
    },
  })
}

export function useUpdateUsuario() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: ({ id, data }: { id: string; data: UsuarioUpdate }) =>
      usuariosService.update(id, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: USUARIOS_KEY })
    },
  })
}

export function useDeleteUsuario() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: (id: string) => usuariosService.delete(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: USUARIOS_KEY })
    },
  })
}
