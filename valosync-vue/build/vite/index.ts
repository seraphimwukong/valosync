/**
 * Vite 配置组装入口：只做 mergeConfig(base, proxy, plugins, optimization)
 * 规则：不写业务逻辑、不写插件细节
 *
 *   // platform/web/vite.config.ts
 *   export default createViteConfig({ platform: 'web' })
 *   // platform/mobile/vite.config.ts
 *   export default createViteConfig({ platform: 'mobile', plugins: [uni()] })
 */
import {
  defineConfig,
  mergeConfig,
  type PluginOption,
  type UserConfig,
  type UserConfigFnObject,
} from 'vite'
import { createBase } from './base.ts'
import { readEnv } from './env.ts'
import { createProxy } from './proxy.ts'
import { createPlugins } from './plugins.auto-import.ts'
import { createOptimization } from './optimization.ts'
import type { Platform } from './resolve.ts'

export interface CreateViteConfigOptions {
  platform: Platform
  /** 平台专有插件（如 uni()），会排在公共插件之前 */
  plugins?: PluginOption[]
  /** dev/preview 端口偏移（同时启动 web 与 mobile 时避免冲突） */
  portOffset?: number
  /** 平台个性化覆盖 */
  overrides?: UserConfig
}

export function createViteConfig(options: CreateViteConfigOptions): UserConfigFnObject {
  const { platform, plugins = [], portOffset = 0, overrides = {} } = options
  return defineConfig(({ mode }) => {
    const env = readEnv(mode)
    env.VITE_APP_PORT += portOffset
    return [
      createBase(platform, env),
      createProxy(env),
      { plugins: createPlugins(platform, env, plugins) },
      platform === 'web' ? createOptimization(env) : {},
      overrides,
    ].reduce<UserConfig>((acc, cur) => mergeConfig(acc, cur), {})
  })
}

export { API_PREFIX } from './proxy.ts'
export { manualChunks, chunkName } from './optimization.ts'
export { createAlias, REPO_ROOT } from './resolve.ts'
export type { Platform } from './resolve.ts'
export type { ViteEnv } from './env.ts'
