import { defineStore } from 'pinia'
import http from '../utils/request'

export const useAuthStore = defineStore('auth', {
  state: () => ({
    token: '',
    user: null,
    ready: false,
    loading: false,
  }),
  getters: {
    role: (state) => state.user?.role || '',
    isLoggedIn: (state) => Boolean(state.token && state.user),
    displayName: (state) => state.user?.real_name || state.user?.username || '',
    initials: (state) => (state.user?.real_name || state.user?.username || '?').slice(-2),
  },
  actions: {
    setSession(data) {
      this.token = data.access_token
      this.user = data.user
      this.ready = true
    },
    async login(username, password) {
      const data = await http.post('/auth/login', { username, password }, { silent: true })
      this.setSession(data)
      return data.user
    },
    async register(payload) {
      const data = await http.post('/auth/register', payload, { silent: true })
      this.setSession(data)
      return data.user
    },
    async refresh() {
      const data = await http.post('/auth/refresh', null, { silent: true })
      this.setSession(data)
      return data
    },
    async bootstrap() {
      if (this.ready) return
      if (this.loading) return
      this.loading = true
      try {
        await this.refresh()
      } catch {
        this.clear()
      } finally {
        this.ready = true
        this.loading = false
      }
    },
    async logout() {
      try {
        await http.post('/auth/logout', null, { silent: true })
      } catch {
        /* 忽略登出接口异常，本地状态必须清理 */
      }
      this.clear()
    },
    clear() {
      this.token = ''
      this.user = null
    },
  },
})
