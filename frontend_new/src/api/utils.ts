import http from './http'

/** 健康检查 */
export function healthCheck(): Promise<{ status: string }> {
  return http.get('/health')
}
