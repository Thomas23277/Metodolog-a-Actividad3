import { api } from '@/shared/services/api'
import type { Carrera, CarreraCreate, CarreraUpdate } from '../types'

export const carrerasService = {
  list() {
    return api.get<Carrera[]>('/admin/carreras/')
  },

  getById(id: string) {
    return api.get<Carrera>(`/admin/carreras/${id}`)
  },

  create(data: CarreraCreate) {
    return api.post<Carrera>('/admin/carreras/', data)
  },

  update(id: string, data: CarreraUpdate) {
    return api.put<Carrera>(`/admin/carreras/${id}`, data)
  },

  delete(id: string) {
    return api.delete(`/admin/carreras/${id}`)
  },
}
