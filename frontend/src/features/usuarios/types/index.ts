export interface Usuario {
  id: string
  tenant_id: string
  email: string
  nombre: string | null
  apellido: string | null
  banco: string | null
  regional: string | null
  legajo: string | null
  legajo_profesional: string | null
  facturador: boolean
  estado: string
  created_at: string
  updated_at: string
}

export interface UsuarioCreate {
  email: string
  password: string
  nombre?: string | null
  apellido?: string | null
  estado?: string
}

export interface UsuarioUpdate {
  email?: string | null
  nombre?: string | null
  apellido?: string | null
  estado?: string | null
}
