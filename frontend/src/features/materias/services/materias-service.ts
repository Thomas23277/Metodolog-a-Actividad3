import { api } from '@/shared/services/api'
import type { Materia, MateriaCreate, MateriaUpdate } from '../types'

export const materiasService = {
  list() {
    return api.get<Materia[]>('/admin/materias/')
  },

  getById(id: string) {
    return api.get<Materia>(`/admin/materias/${id}`)
  },

  create(data: MateriaCreate) {
    return api.post<Materia>('/admin/materias/', data)
  },

  update(id: string, data: MateriaUpdate) {
    return api.put<Materia>(`/admin/materias/${id}`, data)
  },

  delete(id: string) {
    return api.delete(`/admin/materias/${id}`)
  },
}
