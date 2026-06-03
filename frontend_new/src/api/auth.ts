import http from './http'

export interface LoginData {
  username: string
  password: string
}

export interface LoginResponse {
  accessToken: string
  tokenType: string
}

export function login(data: LoginData): Promise<LoginResponse> {
  return http.post('/auth/login', data)
}

export function logout(): Promise<void> {
  return http.post('/auth/logout')
}

export function getCurrentUser(): Promise<{ username: string; role: string }> {
  return http.get('/auth/me')
}
