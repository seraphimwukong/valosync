/**
 * Mobile 端网络初始化：env / store / uni 提示注入 @packages/api-client
 * H5 dev 走 Vite 代理 /api；小程序 / App 直连 VITE_API_BASE_URL（需在小程序后台配置合法域名）
 */
import { setupHttp } from '@packages/api-client'
import { configureDictLoader, configureTokenStorage, useTokenStore } from '@packages/stores'
import { createSecureStorage } from '@packages/utils'
import { baseSystem } from '@/modules'
import { i18n } from '@/i18n'
import { uniAdapter, uniStorage } from '@/utils/uni-adapter'

const HTTP_MESSAGES: Record<string, string> = {
  timeout: 'http.timeout',
  network: 'http.network',
  unauthorized: 'http.unauthorized',
}

function resolveBaseURL(): string {
  const env = import.meta.env
  let base = env.VITE_API_BASE_URL
  // #ifdef H5
  if (env.DEV) base = '/api'
  // #endif
  return base
}

export function setupMobileHttp(): void {
  const env = import.meta.env
  configureTokenStorage(
    createSecureStorage({
      backend: uniStorage,
      // 小程序端无 WebCrypto 时需先 setCryptoProvider() 注入降级实现，否则这里关闭加密
      encrypt: env.VITE_APP_ENCRYPT_STORAGE === 'true' && !!globalThis.crypto?.subtle,
      key: `valosync|${env.VITE_APP_ENV}`,
    })
  )
  configureDictLoader((type) => baseSystem.api.getDictData(type))

  setupHttp({
    baseURL: resolveBaseURL(),
    timeout: Number(env.VITE_API_TIMEOUT),
    adapter: uniAdapter,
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
      uni.reLaunch({ url: '/pages/base-system/login' })
    },
    onError: (msg) => {
      const key = HTTP_MESSAGES[msg]
      uni.showToast({ title: key ? i18n.global.t(key) : msg, icon: 'none' })
    },
  })
}
