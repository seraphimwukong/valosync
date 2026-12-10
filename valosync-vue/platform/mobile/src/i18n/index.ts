/** 移动端国际化：公共基座 + 模块 lang；dev 缺 key 时 console.warn */
import { createAppI18n, type SupportLocale } from '@packages/i18n'
import { moduleLangs } from '@/modules'

const saved = uni.getStorageSync('vs-locale') as SupportLocale | ''

export const i18n = createAppI18n({
  modules: moduleLangs,
  locale: saved || 'zh-CN',
  fallbackLocale: import.meta.env.VITE_I18N_FALLBACK,
  dev: import.meta.env.DEV,
})

export function setLocale(locale: SupportLocale): void {
  i18n.global.locale.value = locale
  uni.setStorageSync('vs-locale', locale)
}
