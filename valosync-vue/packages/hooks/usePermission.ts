/**
 * 权限 hook
 * @example const { hasPermi } = usePermission(); hasPermi('vehicle:info:add')
 */
import { ALL_PERMISSION, useAppStore } from '@packages/stores'

export function usePermission() {
  const app = useAppStore()
  const hasPermi = (code: string | string[]) => {
    const codes = Array.isArray(code) ? code : [code]
    return (
      app.permissions.includes(ALL_PERMISSION) || codes.some((c) => app.permissions.includes(c))
    )
  }
  const hasRole = (role: string | string[]) => {
    const roles = Array.isArray(role) ? role : [role]
    // ROOT：后端平台超级管理员角色编码
    return app.roles.includes('ROOT') || roles.some((r) => app.roles.includes(r))
  }
  return { hasPermi, hasRole }
}
