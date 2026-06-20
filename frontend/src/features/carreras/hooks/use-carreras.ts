import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { carrerasService } from '../services/carreras-service'
import type { CarreraCreate, CarreraUpdate } from '../types'

const CARRERAS_KEY = ['carreras'] as const

export function useCarreras() {
  return useQuery({
    queryKey: CARRERAS_KEY,
    queryFn: async () => {
      const { data } = await carrerasService.list()
      return data
    },
  })
}

export function useCreateCarrera() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: (payload: CarreraCreate) => carrerasService.create(payload),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: CARRERAS_KEY })
    },
  })
}

export function useUpdateCarrera() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: ({ id, data }: { id: string; data: CarreraUpdate }) =>
      carrerasService.update(id, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: CARRERAS_KEY })
    },
  })
}

export function useDeleteCarrera() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: (id: string) => carrerasService.delete(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: CARRERAS_KEY })
    },
  })
}
