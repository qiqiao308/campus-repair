import axios from 'axios'
import { ElMessage } from 'element-plus'
import { useAuthStore } from '../stores/auth'

const http = axios.create({
  baseURL: import.meta.env.VITE_API_BASE || '/api/v1',
  withCredentials: true,
  timeout: 30000,
})

http.interceptors.request.use((config) => {
  const auth = useAuthStore()
  if (auth.token) {
    config.headers.Authorization = `Bearer ${auth.token}`
  }
  return config
})

let refreshTask = null

http.interceptors.response.use(
  (response) => response.data,
  async (error) => {
    const { response, config } = error
    if (!response) {
      if (!config?.silent) ElMessage.error('网络连接异常，请确认后端服务已启动')
      return Promise.reject(error)
    }

    const isAuthCall = (config?.url || '').includes('/auth/')
    if (response.status === 401 && !config._retry && !isAuthCall) {
      config._retry = true
      const auth = useAuthStore()
      try {
        if (!refreshTask) refreshTask = auth.refresh().finally(() => { refreshTask = null })
        await refreshTask
        config.headers.Authorization = `Bearer ${auth.token}`
        return http(config)
      } catch (refreshError) {
        auth.clear()
        if (!location.pathname.startsWith('/login')) {
          location.href = `/login?redirect=${encodeURIComponent(location.pathname + location.search)}`
        }
        return Promise.reject(refreshError)
      }
    }

    const data = response.data || {}
    error.code = data.code
    error.message = data.message || '请求失败，请稍后重试'
    if (!config?.silent) ElMessage.error(error.message)
    return Promise.reject(error)
  },
)

export default http
