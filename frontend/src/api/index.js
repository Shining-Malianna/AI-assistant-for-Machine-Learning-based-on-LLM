// src/api/index.js - Axios 实例配置
import axios from 'axios'
import { useAuthStore } from '@/store/auth.js'
import router from '@/router/index.js'

const api = axios.create({
  baseURL: '/api',
  timeout: 300000,  // 5分钟超时（DeepSeek生成拓展推荐可能需要较长时间）
  headers: { 'Content-Type': 'application/json' },
})

// ── 请求拦截器：自动附加 JWT Token ───────────────────────────────────────────
api.interceptors.request.use(
  (config) => {
    const auth = useAuthStore()
    if (auth.token) {
      config.headers.Authorization = `Bearer ${auth.token}`
    }
    return config
  },
  (error) => Promise.reject(error)
)

// ── 响应拦截器：统一处理错误 ─────────────────────────────────────────────────
api.interceptors.response.use(
  (response) => response.data,  // 直接返回 data，省去 .data 调用
  (error) => {
    if (error.response) {
      const { status, data } = error.response

      // Token 过期或无效 → 强制退出
      if (status === 401) {
        const auth = useAuthStore()
        auth.logout()
        router.push({ name: 'home' })
      }

      // 返回后端的错误信息
      return Promise.reject(data || { message: `请求失败（${status}）` })
    }

    // 网络错误
    if (error.code === 'ECONNABORTED') {
      return Promise.reject({ message: '请求超时，请检查网络或稍后重试' })
    }
    return Promise.reject({ message: '网络连接失败，请检查后端服务是否启动' })
  }
)

export default api
