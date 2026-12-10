/**
 * 开发代理：/api -> VITE_API_BASE_URL（不 hardcode 地址），超时与 VITE_API_TIMEOUT 同源
 */
import type { UserConfig } from 'vite'
import type { ViteEnv } from './env.ts'

/** 前端在 dev 下请求的统一前缀，api-client 的 baseURL 在 dev 时取此值 */
export const API_PREFIX = '/api'

export function createProxy(env: ViteEnv): UserConfig {
  const proxy = {
    [API_PREFIX]: {
      target: env.VITE_API_BASE_URL,
      changeOrigin: true,
      secure: false,
      timeout: env.VITE_API_TIMEOUT,
      proxyTimeout: env.VITE_API_TIMEOUT,
      rewrite: (path: string) => path.replace(new RegExp(`^${API_PREFIX}`), ''),
    },
  }
  return {
    server: { host: true, port: env.VITE_APP_PORT, proxy },
    preview: { host: true, port: env.VITE_APP_PORT, proxy },
  }
}
