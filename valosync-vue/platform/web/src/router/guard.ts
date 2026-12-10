import type { Router } from 'vue-router'
import { useTokenStore } from '@packages/stores'
import { i18n } from '@/i18n'
import { baseSystem } from '@/modules'

export function setupGuard(router: Router): void {
  router.beforeEach(async (to) => {
    const token = useTokenStore()
    await token.restore()
    if (to.meta.public) return token.isLogin && to.name === 'login' ? '/' : true
    if (!token.isLogin) return { path: '/login', query: { redirect: to.fullPath } }
    try {
      await baseSystem.ensureAuth()
    } catch {
      token.clear()
      return { path: '/login', query: { redirect: to.fullPath } }
    }
    return true
  })
  router.afterEach((to) => {
    const title = to.meta.title ? i18n.global.t(to.meta.title) : ''
    document.title = [title, import.meta.env.VITE_APP_TITLE].filter(Boolean).join(' - ')
  })
}
