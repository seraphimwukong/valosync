/**
 * 模块出口（CI 强校验）：必须导出 { api, webRoutes, mobileRoutes, lang }
 * platform 只能经此文件引用本模块
 */
export * as api from './api'
export { webRoutes } from './router/web'
export { mobileRoutes } from './router/mobile'
export { lang } from './lang'
export { ensureAuth, signIn, signOut } from './session'
