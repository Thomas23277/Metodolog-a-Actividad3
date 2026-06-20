import { api } from '@/shared/services/api'
import type {
  LoginRequest,
  LoginResult,
  Verify2FARequest,
  ForgotPasswordRequest,
  ResetPasswordRequest,
  RefreshRequest,
  RefreshResponse,
  UserInfo,
} from '../types'

export const authService = {
  login(data: LoginRequest) {
    return api.post<LoginResult>('/auth/login', data)
  },

  verify2FA(data: Verify2FARequest) {
    return api.post<{ access_token: string; refresh_token: string; user: UserInfo }>(
      '/auth/2fa/verify',
      data,
    )
  },

  forgotPassword(data: ForgotPasswordRequest) {
    return api.post('/auth/forgot-password', data)
  },

  resetPassword(data: ResetPasswordRequest) {
    return api.post('/auth/reset-password', data)
  },

  refresh(data: RefreshRequest) {
    return api.post<RefreshResponse>('/auth/refresh', data)
  },

  logout() {
    return api.post('/auth/logout')
  },

  me() {
    return api.get<UserInfo>('/auth/me')
  },
}
