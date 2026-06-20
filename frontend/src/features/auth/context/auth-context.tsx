import {
  createContext,
  useCallback,
  useEffect,
  useMemo,
  useReducer,
} from 'react'
import type { ReactNode } from 'react'
import { authService } from '../services/auth-service'
import { tokenStorage } from '@/lib/utils'
import type {
  AuthState,
  LoginRequest,
  LoginResponse,
  LoginResult,
  UserInfo,
} from '../types'

/* ── State ── */
const initialState: AuthState = {
  user: null,
  isAuthenticated: false,
  isLoading: true, // starts true while we check stored tokens
}

type AuthAction =
  | { type: 'SET_USER'; payload: UserInfo }
  | { type: 'CLEAR_USER' }
  | { type: 'SET_LOADING'; payload: boolean }

function authReducer(state: AuthState, action: AuthAction): AuthState {
  switch (action.type) {
    case 'SET_USER':
      return { user: action.payload, isAuthenticated: true, isLoading: false }
    case 'CLEAR_USER':
      return { user: null, isAuthenticated: false, isLoading: false }
    case 'SET_LOADING':
      return { ...state, isLoading: action.payload }
    default:
      return state
  }
}

/* ── Context ── */
export interface AuthContextValue extends AuthState {
  login: (data: LoginRequest) => Promise<LoginResult>
  verify2FA: (preAuthToken: string, code: string) => Promise<void>
  logout: () => Promise<void>
  preAuthToken: string | null
}

export const AuthContext = createContext<AuthContextValue | undefined>(undefined)

/* ── Provider ── */
export function AuthProvider({ children }: { children: ReactNode }) {
  const [state, dispatch] = useReducer(authReducer, initialState)

  const checkSession = useCallback(async () => {
    const token = tokenStorage.getAccessToken()
    if (!token) {
      dispatch({ type: 'SET_LOADING', payload: false })
      return
    }
    try {
      const { data } = await authService.me()
      dispatch({ type: 'SET_USER', payload: data })
    } catch {
      // Token invalid or expired — clear everything
      tokenStorage.clear()
      dispatch({ type: 'CLEAR_USER' })
    }
  }, [])

  useEffect(() => {
    checkSession()
  }, [checkSession])

  const login = useCallback(async (loginData: LoginRequest): Promise<LoginResult> => {
    const { data } = await authService.login(loginData)

    // Store tokens and fetch user info on normal login
    if (!('requires_2fa' in data) || !data.requires_2fa) {
      const loginResp = data as LoginResponse
      tokenStorage.setAccessToken(loginResp.access_token)
      if (loginResp.refresh_token) {
        tokenStorage.setRefreshToken(loginResp.refresh_token)
      }

      try {
        const { data: userData } = await authService.me()
        dispatch({ type: 'SET_USER', payload: userData })
      } catch {
        // If /auth/me fails, still return data; user will be redirected to login
      }
    }

    return data
  }, [])

  const verify2FA = useCallback(
    async (preAuthToken: string, code: string): Promise<void> => {
      const { data } = await authService.verify2FA({
        pre_auth_token: preAuthToken,
        code,
      })
      tokenStorage.setAccessToken(data.access_token)
      tokenStorage.setRefreshToken(data.refresh_token)
      dispatch({ type: 'SET_USER', payload: data.user })
    },
    [],
  )

  const logout = useCallback(async () => {
    try {
      await authService.logout()
    } catch {
      // even if the server call fails, clear local state
    }
    tokenStorage.clear()
    dispatch({ type: 'CLEAR_USER' })
  }, [])

  const value = useMemo<AuthContextValue>(
    () => ({
      ...state,
      login,
      verify2FA,
      logout,
      preAuthToken: null,
    }),
    [state, login, verify2FA, logout],
  )

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}
