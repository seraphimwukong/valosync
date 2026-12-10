/**
 * 登录会话逻辑（双端复用）：调用登录接口 → 写入 token store → 拉取权限
 * dev 环境仅在「后端不可达（网络错误/超时）」时使用模拟 token，账号密码错误等业务错误照常抛出
 */
import { HttpError } from '@packages/api-client'
import { useAppStore, useTokenStore } from '@packages/stores'
import {
  getUserInfo,
  login,
  logout,
  type LoginParams,
  type UserInfo,
} from '@modules/base-system/api'

export interface SignInResult {
  mocked: boolean
  /** 后端要求强制修改密码（首次登录 / 管理员重置） */
  pwdMustChange?: boolean
}

const MOCK_PREFIX = 'dev-mock-'

function applyUserInfo(info: UserInfo): void {
  const app = useAppStore()
  app.setAuth(info.permissions, info.roles)
  app.setTenant({
    userId: info.user.id,
    deptId: info.user.deptId,
    companyId: info.user.companyId,
    groupId: info.user.groupId,
  })
}

export async function signIn(params: LoginParams, allowMock: boolean): Promise<SignInResult> {
  const token = useTokenStore()
  try {
    const res = await login(params)
    await token.setTokens(res.accessToken, res.refreshToken)
    applyUserInfo(await getUserInfo())
    return { mocked: false, pwdMustChange: res.pwdMustChange }
  } catch (e) {
    const unreachable = e instanceof HttpError && e.status === 0
    if (!allowMock || !unreachable) throw e
    await token.setTokens(`${MOCK_PREFIX}${Date.now()}`, '')
    useAppStore().setAuth(['*:*:*'], ['ROOT'])
    return { mocked: true }
  }
}

/**
 * 刷新页面后恢复权限：token 已持久化但 app store（权限/角色）在内存中，需要重新拉取
 * dev 模拟 token 直接恢复为超级权限
 */
export async function ensureAuth(): Promise<void> {
  const token = useTokenStore()
  const app = useAppStore()
  if (!token.isLogin || app.permissions.length) return
  if (token.accessToken.startsWith(MOCK_PREFIX)) {
    app.setAuth(['*:*:*'], ['ROOT'])
    return
  }
  applyUserInfo(await getUserInfo())
}

/** 退出：先通知后端拉黑 access/refresh token（失败不影响本地退出），再清本地状态 */
export async function signOut(): Promise<void> {
  const token = useTokenStore()
  if (token.accessToken && !token.accessToken.startsWith(MOCK_PREFIX)) {
    try {
      await logout(token.refreshToken || undefined)
    } catch {
      // 令牌已过期 / 网络异常：本地照常退出
    }
  }
  token.clear()
  useAppStore().reset()
}
