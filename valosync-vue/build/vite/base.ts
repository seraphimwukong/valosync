/**
 * 基础配置：resolve（来自 resolve.ts）、server.fs、envDir、define
 * 规则：不写 env 分支
 */
import type { UserConfig } from 'vite'
import { createResolve, REPO_ROOT, type Platform } from './resolve.ts'
import { ENV_DIR, type ViteEnv } from './env.ts'

export function createBase(platform: Platform, env: ViteEnv): UserConfig {
  return {
    envDir: ENV_DIR,
    envPrefix: ['VITE_'],
    resolve: createResolve(platform),
    server: {
      fs: { allow: [REPO_ROOT] },
    },
    define: {
      __APP_PLATFORM__: JSON.stringify(platform),
      __APP_ENV__: JSON.stringify(env.VITE_APP_ENV),
      __APP_BUILD_TIME__: JSON.stringify(new Date().toISOString()),
    },
  }
}
