/**
 * 业务模块聚合（移动端）：只经各模块 index.ts 引用
 * 移动端页面由 scripts/gen-mobile-pages.mjs 根据各模块 mobileRoutes 生成 pages.json + 包装页
 */
import type { MobileRoute } from '@packages/utils'
import type { ModuleLang } from '@packages/i18n'
import * as baseSystem from '@modules/base-system'
import * as hrms from '@modules/hrms'
import * as wms from '@modules/wms'
import * as vehicle from '@modules/vehicle'
import * as fuel from '@modules/fuel'
import * as maintenance from '@modules/maintenance'

interface MobileModule {
  name: string
  mobileRoutes: MobileRoute[]
  lang: ModuleLang
}

/** 有移动端页面的模块（print-template / report / report-design 首版仅 Web） */
export const mobileModules: MobileModule[] = [
  { name: 'vehicle', ...vehicle },
  { name: 'fuel', ...fuel },
  { name: 'maintenance', ...maintenance },
  { name: 'wms', ...wms },
  { name: 'hrms', ...hrms },
  { name: 'base-system', ...baseSystem },
]

export const moduleLangs: ModuleLang[] = mobileModules.map((m) => m.lang)

export { baseSystem }
