/**
 * 基础系统接口：登录 / 用户信息 / token 刷新 / 字典
 * 对接 valosync-django：路径前缀 /v1（baseURL 已含 /api），响应外壳 { code: "00000", msg, data }
 */
import { http } from '@packages/api-client'
import type { DictItem, PageResult } from '@packages/utils'

export interface LoginParams {
  username: string
  password: string
  /** 前端暂未使用：后端按账号自动定位集团/公司，切换公司走 X-Company-ID */
  tenantName?: string
  /** 图形验证码（后端 CAPTCHA_ENABLED=true 时必填，dev 默认关闭） */
  captchaId?: string
  captchaCode?: string
}

export interface LoginResult {
  tokenType?: string
  accessToken: string
  refreshToken: string
  expiresIn?: number
  /** true：首次登录/密码被重置，需强制改密 */
  pwdMustChange?: boolean
  pwdExpireInDays?: number
  pwdRemind?: boolean
}

export interface UserInfo {
  user: {
    id: string
    username: string
    nickname: string
    avatar?: string
    deptId?: string
    companyId?: string
    groupId?: string
  }
  roles: string[]
  permissions: string[]
  /** 当前租户上下文（集团/公司名称、是否平台超管等） */
  tenant?: TenantInfo
  pwdMustChange?: boolean
}

export interface TenantInfo {
  groupId?: string | null
  groupName?: string | null
  companyId?: string | null
  companyName?: string | null
  companyCode?: string | null
  homeCompanyId?: string | null
  deptId?: string | null
  adminType?: number
  isPlatformAdmin?: boolean
  dataScopes?: number[]
}

/** GET /v1/users/me 原始返回 */
interface MeResult {
  userId: string
  username: string
  nickname: string
  avatar?: string | null
  roles: string[]
  perms: string[]
  tenant: TenantInfo | null
  pwdMustChange?: boolean
}

export const login = ({ username, password, captchaId, captchaCode }: LoginParams) =>
  http.post<LoginResult>('/v1/auth/login', { username, password, captchaId, captchaCode })

/** 退出：同时注销 refreshToken，防止退出后仍能续期 */
export const logout = (refreshToken?: string) =>
  http.del<void>('/v1/auth/logout', undefined, {
    data: refreshToken ? { refreshToken } : undefined,
    skipAuthRefresh: true,
  })

/** 刷新令牌失效时后端返回 HTTP 401（A0231），必须跳过 api-client 的 401 自动刷新，否则死锁 */
export const refreshToken = (refreshToken: string) =>
  http.post<LoginResult>(
    '/v1/auth/refresh-token',
    { refreshToken },
    { skipAuthRefresh: true }
  )

export const getCaptcha = () =>
  http.get<{ captchaId: string; captchaBase64: string }>('/v1/auth/captcha')

export const getUserInfo = async (): Promise<UserInfo> => {
  const me = await http.get<MeResult>('/v1/users/me')
  const tenant = me.tenant ?? undefined
  return {
    user: {
      id: me.userId,
      username: me.username,
      nickname: me.nickname,
      avatar: me.avatar ?? undefined,
      deptId: tenant?.deptId ?? undefined,
      companyId: tenant?.companyId ?? undefined,
      groupId: tenant?.groupId ?? undefined,
    },
    roles: me.roles ?? [],
    permissions: me.perms ?? [],
    tenant,
    pwdMustChange: me.pwdMustChange,
  }
}

/** 字典项：GET /v1/dicts/{dictCode}/items/options → [{ value, label, tagType }] */
export const getDictData = async (type: string): Promise<DictItem[]> => {
  const items = await http.get<{ value: string; label: string; tagType?: string }[]>(
    `/v1/dicts/${encodeURIComponent(type)}/items/options`
  )
  return items.map((i) => ({ label: i.label, value: i.value, type: i.tagType }))
}

/** 用户分页：后端页码参数为 pageNum */
export const getUserPage = ({ pageNo, pageSize }: { pageNo: number; pageSize: number }) =>
  http.get<PageResult<Record<string, unknown>>>('/v1/users', { pageNum: pageNo, pageSize })
