import { api } from '@/shared/services/api'
import type { Usuario, UsuarioCreate, UsuarioUpdate } from '../types'

export const usuariosService = {
  list() {
    return api.get<Usuario[]>('/admin/usuarios/')
  },

  getById(id: string) {
    return api.get<Usuario>(`/admin/usuarios/${id}`)
  },

  create(data: UsuarioCreate) {
    return api.post<Usuario>('/admin/usuarios/', data)
  },

  update(id: string, data: UsuarioUpdate) {
    return api.put<Usuario>(`/admin/usuarios/${id}`, data)
  },

  delete(id: string) {
    return api.delete(`/admin/usuarios/${id}`)
  },
}
