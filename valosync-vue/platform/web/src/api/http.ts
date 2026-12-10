/**
 * Web 端网络初始化：把 env / store / UI 提示注入 @packages/api-client（packages 不读 env、不依赖 UI）
 */
import { ElMessage } from 'element-plus'
import { setupHttp, type HttpConfig } from '@packages/api-client'
import { configureDictLoader, configureTokenStorage, useTokenStore } from '@packages/stores'
import { createSecureStorage } from '@packages/utils'
import { baseSystem } from '@/modules'
import { i18n } from '@/i18n'
import { router } from '@/router'

/** dev 走 Vite 代理（build/vite/proxy.ts 的 /api 前缀），其余环境直连 VITE_API_BASE_URL */
const DEV_API_PREFIX = '/api'

const HTTP_MESSAGES: Record<string, string> = {
  timeout: 'http.timeout',
  network: 'http.network',
  unauthorized: 'http.unauthorized',
}

export function setupWebHttp(): void {
  const env = import.meta.env
  // Token 存 sessionStorage；VITE_APP_ENCRYPT_STORAGE=true 时 AES-GCM 加密。
  // 口令由运行时环境派生，仅防明文直读；真正的防护依赖后端短时效 token / HttpOnly Cookie。
  // crypto.subtle 只在安全上下文（HTTPS / localhost）可用：用局域网 IP 以 http 访问时降级为不加密，
  // 否则写 token 会抛错导致登录“无反应”
  const canEncrypt = !!globalThis.crypto?.subtle
  if (env.VITE_APP_ENCRYPT_STORAGE === 'true' && !canEncrypt) {
    console.warn('[valosync] 非安全上下文（非 HTTPS/localhost），token 存储加密已降级关闭')
  }
  configureTokenStorage(
    createSecureStorage({
      backend: sessionStorage,
      encrypt: env.VITE_APP_ENCRYPT_STORAGE === 'true' && canEncrypt,
      key: `${location.host}|${navigator.userAgent}`,
    })
  )
  configureDictLoader((type) => baseSystem.api.getDictData(type))

  const config: HttpConfig = {
    baseURL: env.DEV ? DEV_API_PREFIX : env.VITE_API_BASE_URL,
    timeout: Number(env.VITE_API_TIMEOUT),
    // VITE_API_SIGN_SECRET 只由 CI Secrets 通过 process.env 注入，不存在于任何 .env 文件
    sign: { enabled: env.VITE_API_SIGN_ENABLED === 'true', secret: env.VITE_API_SIGN_SECRET },
    getToken: () => useTokenStore().accessToken,
    refreshToken: async () => {
      const store = useTokenStore()
      if (!store.refreshToken) return false
      try {
        const res = await baseSystem.api.refreshToken(store.refreshToken)
        await store.setTokens(res.accessToken, res.refreshToken)
        return true
      } catch {
        return false
      }
    },
    onUnauthorized: () => {
      useTokenStore().clear()
      void router.push({ path: '/login', query: { redirect: router.currentRoute.value.fullPath } })
    },
    onError: (msg) => {
      const key = HTTP_MESSAGES[msg]
      ElMessage.error({ message: key ? i18n.global.t(key) : msg, grouping: true })
    },
  }
  setupHttp(config)
}
