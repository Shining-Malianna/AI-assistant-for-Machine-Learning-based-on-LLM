// src/api/auth.js - 认证接口
import api from './index.js'

/** 注册新用户 */
export const register = (data) => api.post('/auth/register', data)

/** 用户登录 */
export const login = (data) => api.post('/auth/login', data)

/** 退出登录 */
export const logout = () => api.post('/auth/logout')
