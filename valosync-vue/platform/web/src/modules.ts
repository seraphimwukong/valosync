/**
 * 业务模块聚合（唯一入口）：只经各模块 index.ts 引用，新增模块只需在此登记
 * 模块出口约定 { api, webRoutes, mobileRoutes, lang }（scripts/check-modules.mjs 强校验）
 */
import type { RouteRecordRaw } from 'vue-router'
import type { ModuleLang } from '@packages/i18n'
import * as baseSystem from '@modules/base-system'
import * as hrms from '@modules/hrms'
import * as wms from '@modules/wms'
import * as vehicle from '@modules/vehicle'
import * as fuel from '@modules/fuel'
import * as maintenance from '@modules/maintenance'
import * as printTemplate from '@modules/print-template'
import * as report from '@modules/report'
import * as reportDesign from '@modules/report-design'

interface AppModule {
  webRoutes: RouteRecordRaw[]
  lang: ModuleLang
}

export const appModules: AppModule[] = [
  baseSystem,
  vehicle,
  fuel,
  maintenance,
  wms,
  hrms,
  report,
  reportDesign,
  printTemplate,
]

/** 动态业务路由 */
export const asyncRoutes: RouteRecordRaw[] = appModules.flatMap((m) => m.webRoutes)

/** 模块语言包 */
export const moduleLangs: ModuleLang[] = appModules.map((m) => m.lang)

export { baseSystem }
