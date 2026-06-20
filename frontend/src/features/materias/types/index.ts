export interface Materia {
  id: string
  tenant_id: string
  codigo: string
  nombre: string
  estado: 'activa' | 'inactiva'
  created_at: string
  updated_at: string
}

export interface MateriaCreate {
  codigo: string
  nombre: string
  estado?: 'activa' | 'inactiva'
}

export interface MateriaUpdate {
  codigo?: string
  nombre?: string
  estado?: 'activa' | 'inactiva'
}
