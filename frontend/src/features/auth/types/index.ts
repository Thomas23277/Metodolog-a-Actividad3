export interface LoginRequest {
  email: string
  password: string
  tenant_slug: string
}

export interface LoginResponse {
  access_token: string
  refresh_token: string
  token_type: string
  user: UserInfo
}

export interface LoginResponse2FA {
  requires_2fa: true
  pre_auth_token: string
  user: UserInfo
}

export type LoginResult = LoginResponse | LoginResponse2FA

export interface Verify2FARequest {
  pre_auth_token: string
  code: string
}

export interface ForgotPasswordRequest {
  email: string
}

export interface ResetPasswordRequest {
  token: string
  password: string
}

export interface RefreshRequest {
  refresh_token: string
}

export interface RefreshResponse {
  access_token: string
  refresh_token?: string
}

export interface UserInfo {
  id: string
  email: string
  nombre: string
  apellido: string
  roles: string[]
  permisos: string[]
}

export interface AuthState {
  user: UserInfo | null
  isAuthenticated: boolean
  isLoading: boolean
}
