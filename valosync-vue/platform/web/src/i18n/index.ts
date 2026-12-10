/**
 * Web 国际化：@packages/i18n 公共基座 + 各模块 lang（经 @/modules 聚合）
 * dev 下缺失 key → console.warn + 告警面板（components/MissingKeysPanel.vue）
 */
import { createAppI18n, type SupportLocale } from '@packages/i18n'
import { moduleLangs } from '@/modules'

export const LOCALE_KEY = 'vs-locale'

export const i18n = createAppI18n({
  modules: moduleLangs,
  locale: (localStorage.getItem(LOCALE_KEY) as SupportLocale | null) ?? 'zh-CN',
  fallbackLocale: import.meta.env.VITE_I18N_FALLBACK,
  dev: import.meta.env.DEV,
})

export function setLocale(locale: SupportLocale): void {
  i18n.global.locale.value = locale
  localStorage.setItem(LOCALE_KEY, locale)
  document.documentElement.lang = locale
}
