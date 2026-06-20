import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { materiasService } from '../services/materias-service'
import type { MateriaCreate, MateriaUpdate } from '../types'

const MATERIAS_KEY = ['materias'] as const

export function useMaterias() {
  return useQuery({
    queryKey: MATERIAS_KEY,
    queryFn: async () => {
      const { data } = await materiasService.list()
      return data
    },
  })
}

export function useCreateMateria() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: (payload: MateriaCreate) => materiasService.create(payload),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: MATERIAS_KEY })
    },
  })
}

export function useUpdateMateria() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: ({ id, data }: { id: string; data: MateriaUpdate }) =>
      materiasService.update(id, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: MATERIAS_KEY })
    },
  })
}

export function useDeleteMateria() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: (id: string) => materiasService.delete(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: MATERIAS_KEY })
    },
  })
}
