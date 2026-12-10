/**
 * 国际化基座：公共语言 + 模块语言合并；dev 下缺失 key 记录到 missingKeys 并 console.warn（供告警面板展示）
 */
import { reactive } from 'vue'
import { createI18n } from 'vue-i18n'
import zhCN from './zh-CN'
import enUS from './en-US'

export const SUPPORT_LOCALES = ['zh-CN', 'en-US'] as const
export type SupportLocale = (typeof SUPPORT_LOCALES)[number]

export type ModuleLang = Partial<Record<SupportLocale, Record<string, unknown>>>

export const baseMessages = { 'zh-CN': zhCN, 'en-US': enUS }

/** dev 告警面板数据源：`${locale}:${key}` */
export const missingKeys = reactive(new Set<string>())

type Dict = Record<string, unknown>
const isObj = (v: unknown): v is Dict => !!v && typeof v === 'object' && !Array.isArray(v)

export function deepMerge(target: Dict, ...sources: Dict[]): Dict {
  for (const src of sources) {
    for (const [k, v] of Object.entries(src)) {
      target[k] = isObj(v) && isObj(target[k]) ? deepMerge({ ...(target[k] as Dict) }, v) : v
    }
  }
  return target
}

/** 合并公共语言 + 模块语言 */
export function mergeMessages(modules: ModuleLang[]): Record<SupportLocale, Dict> {
  const out = {} as Record<SupportLocale, Dict>
  for (const l of SUPPORT_LOCALES) {
    out[l] = deepMerge({}, baseMessages[l], ...modules.map((m) => (m[l] ?? {}) as Dict))
  }
  return out
}

export interface CreateAppI18nOptions {
  modules: ModuleLang[]
  locale?: SupportLocale
  fallbackLocale?: string
  dev?: boolean
}

export function createAppI18n(opts: CreateAppI18nOptions) {
  return createI18n({
    legacy: false,
    globalInjection: true,
    locale: opts.locale ?? 'zh-CN',
    fallbackLocale: opts.fallbackLocale ?? 'zh-CN',
    // 消息按运行时合并，不做 key 级别的类型推导（避免 TS2589 深度实例化），key 校验交给 dev 缺失告警
    messages: mergeMessages(opts.modules) as Record<never, never>,
    missingWarn: false,
    fallbackWarn: false,
    missing: (locale: string, key: string) => {
      if (!opts.dev) return
      const id = `${locale}:${key}`
      if (!missingKeys.has(id)) {
        missingKeys.add(id)
        console.warn(`[i18n] missing key "${key}" for locale "${locale}"`)
      }
    },
  })
}

export { zhCN, enUS }

export type AppI18n = ReturnType<typeof createAppI18n>
