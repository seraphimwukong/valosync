/// <reference types="vite/client" />

interface ImportMetaEnv {
  readonly VITE_APP_ENV: 'dev' | 'stag' | 'prod'
  readonly VITE_APP_TITLE: string
  readonly VITE_APP_PORT: string
  readonly VITE_API_BASE_URL: string
  readonly VITE_API_TIMEOUT: string
  readonly VITE_API_SIGN_ENABLED: string
  readonly VITE_API_SIGN_SECRET_ID: string
  /** 仅由 CI Secrets 注入 process.env，任何 .env 文件中都不允许出现 */
  readonly VITE_API_SIGN_SECRET?: string
  readonly VITE_APP_ENCRYPT_STORAGE: string
  readonly VITE_BUILD_SOURCEMAP: string
  readonly VITE_BUILD_DROP_CONSOLE: string
  readonly VITE_I18N_FALLBACK: string
}

interface ImportMeta {
  readonly env: ImportMetaEnv
}

/** build/vite/base.ts define */
declare const __APP_PLATFORM__: 'web' | 'mobile'
declare const __APP_ENV__: 'dev' | 'stag' | 'prod'
declare const __APP_BUILD_TIME__: string
