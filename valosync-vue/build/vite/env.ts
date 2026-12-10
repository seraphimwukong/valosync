/**
 * 环境变量读取：唯一 loadEnv 入口，其他文件只接收解析后的 ViteEnv（不自行读 env）
 */
import { loadEnv } from 'vite'
import { REPO_ROOT } from './resolve.ts'

export interface ViteEnv {
  VITE_APP_ENV: 'dev' | 'stag' | 'prod'
  VITE_APP_TITLE: string
  VITE_APP_PORT: number
  VITE_API_BASE_URL: string
  VITE_API_TIMEOUT: number
  VITE_API_SIGN_ENABLED: boolean
  VITE_API_SIGN_SECRET_ID: string
  VITE_APP_ENCRYPT_STORAGE: boolean
  VITE_BUILD_SOURCEMAP: boolean
  VITE_BUILD_DROP_CONSOLE: boolean
  VITE_I18N_FALLBACK: string
  /** 仅 ANALYZE=true 时启用 visualizer */
  ANALYZE: boolean
}

export const ENV_DIR = REPO_ROOT

export function readEnv(mode: string): ViteEnv {
  const raw = loadEnv(mode, ENV_DIR, ['VITE_', 'ANALYZE'])
  const bool = (v?: string) => v === 'true'
  return {
    VITE_APP_ENV: (raw.VITE_APP_ENV ?? 'dev') as ViteEnv['VITE_APP_ENV'],
    VITE_APP_TITLE: raw.VITE_APP_TITLE ?? '',
    VITE_APP_PORT: Number(raw.VITE_APP_PORT ?? 3100),
    VITE_API_BASE_URL: raw.VITE_API_BASE_URL ?? '',
    VITE_API_TIMEOUT: Number(raw.VITE_API_TIMEOUT ?? 15000),
    VITE_API_SIGN_ENABLED: bool(raw.VITE_API_SIGN_ENABLED),
    VITE_API_SIGN_SECRET_ID: raw.VITE_API_SIGN_SECRET_ID ?? '',
    VITE_APP_ENCRYPT_STORAGE: bool(raw.VITE_APP_ENCRYPT_STORAGE),
    VITE_BUILD_SOURCEMAP: bool(raw.VITE_BUILD_SOURCEMAP),
    VITE_BUILD_DROP_CONSOLE: bool(raw.VITE_BUILD_DROP_CONSOLE),
    VITE_I18N_FALLBACK: raw.VITE_I18N_FALLBACK ?? 'zh-CN',
    ANALYZE: bool(process.env.ANALYZE ?? raw.ANALYZE),
  }
}
