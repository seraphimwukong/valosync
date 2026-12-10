/**
 * 应用 store（跨端纯逻辑）：语言、权限码、角色、租户（Group → Company → Dept → User）
 * UI 强相关状态（侧栏折叠、主题等）放在各自 platform
 */
import { defineStore } from 'pinia'

export type AppLocale = 'zh-CN' | 'en-US'

export interface TenantContext {
  groupId?: string
  companyId?: string
  deptId?: string
  userId?: string
}

export const ALL_PERMISSION = '*:*:*'

export const useAppStore = defineStore('vs-app', {
  state: () => ({
    locale: 'zh-CN' as AppLocale,
    permissions: [] as string[],
    roles: [] as string[],
    tenant: {} as TenantContext,
  }),
  actions: {
    setLocale(locale: AppLocale) {
      this.locale = locale
    },
    setAuth(permissions: string[], roles: string[] = []) {
      this.permissions = permissions
      this.roles = roles
    },
    setTenant(tenant: TenantContext) {
      this.tenant = { ...this.tenant, ...tenant }
    },
    reset() {
      this.permissions = []
      this.roles = []
      this.tenant = {}
    },
  },
})
