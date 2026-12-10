/**
 * Token store（跨端）：持久化通过平台注入的 SecureStorage（web: sessionStorage + AES-GCM；mobile: uni storage）
 */
import { defineStore } from 'pinia'
import { createMemoryStorage, createSecureStorage, type SecureStorage } from '@packages/utils'

let storage: SecureStorage = createSecureStorage({ backend: createMemoryStorage(), encrypt: false })

/** 平台启动时调用，注入持久化实现 */
export function configureTokenStorage(s: SecureStorage): void {
  storage = s
}

export const useTokenStore = defineStore('vs-token', {
  state: () => ({
    accessToken: '',
    refreshToken: '',
    restored: false,
  }),
  getters: {
    isLogin: (s) => !!s.accessToken,
  },
  actions: {
    async restore() {
      if (this.restored) return
      this.accessToken = (await storage.get('access_token')) ?? ''
      this.refreshToken = (await storage.get('refresh_token')) ?? ''
      this.restored = true
    },
    async setTokens(accessToken: string, refreshToken = '') {
      this.accessToken = accessToken
      this.refreshToken = refreshToken
      await storage.set('access_token', accessToken)
      await storage.set('refresh_token', refreshToken)
    },
    clear() {
      this.accessToken = ''
      this.refreshToken = ''
      storage.remove('access_token')
      storage.remove('refresh_token')
    },
  },
})
