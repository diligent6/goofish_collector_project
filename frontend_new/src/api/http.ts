import axios from 'axios'
import type { AxiosInstance, AxiosError } from 'axios'
import { ElMessage } from 'element-plus'

const http: AxiosInstance = axios.create({
  baseURL: '/api',
  timeout: 30000,
  headers: { 'Content-Type': 'application/json' },
})

// 响应拦截器：统一解包 data + 错误处理
http.interceptors.response.use(
  (res) => res.data,
  (err: AxiosError<{ detail?: string; message?: string }>) => {
    const status = err.response?.status
    const detail = err.response?.data?.detail || err.response?.data?.message || err.message

    if (status === 401) {
      // 未授权 — 可以后续跳登录
      ElMessage.error('登录已过期，请重新登录')
    } else if (status === 403) {
      ElMessage.error('权限不足')
    } else if (status === 404) {
      console.warn('[API 404]', err.config?.url)
    } else if (status && status >= 500) {
      ElMessage.error(`服务器错误: ${detail}`)
    } else if (err.code === 'ECONNABORTED') {
      ElMessage.error('请求超时，请检查网络')
    }

    return Promise.reject(err)
  },
)

export default http
