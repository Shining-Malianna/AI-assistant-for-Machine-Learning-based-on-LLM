// src/store/auth.js - Pinia 用户认证状态管理
import { defineStore } from 'pinia'

export const useAuthStore = defineStore('auth', {
  state: () => ({
    // 从 localStorage 恢复持久化状态（页面刷新后不丢失登录状态）
    token: localStorage.getItem('ml_token') || null,
    user: JSON.parse(localStorage.getItem('ml_user') || 'null'),
  }),

  getters: {
    /** 是否已登录 */
    isLoggedIn: (state) => !!state.token,
    /** 是否为学生 */
    isStudent: (state) => state.user?.user_type === 'stu',
    /** 是否为教师 */
    isTeacher: (state) => state.user?.user_type === 'teacher',
    /** 显示名称 */
    displayName: (state) => state.user?.name || '未登录',
  },

  actions: {
    /**
     * 登录成功后保存 Token 和用户信息
     * @param {string} token JWT Token
     * @param {{user_id, name, user_type}} user 用户信息
     */
    login(token, user) {
      this.token = token
      this.user = user
      localStorage.setItem('ml_token', token)
      localStorage.setItem('ml_user', JSON.stringify(user))
    },

    /** 退出登录，清除本地存储 */
    logout() {
      this.token = null
      this.user = null
      localStorage.removeItem('ml_token')
      localStorage.removeItem('ml_user')
    },
  },
})
