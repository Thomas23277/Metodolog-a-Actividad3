export interface Carrera {
  id: string
  tenant_id: string
  codigo: string
  nombre: string
  estado: 'activa' | 'inactiva'
  created_at: string
  updated_at: string
}

export interface CarreraCreate {
  codigo: string
  nombre: string
  estado?: 'activa' | 'inactiva'
}

export interface CarreraUpdate {
  codigo?: string
  nombre?: string
  estado?: 'activa' | 'inactiva'
}
