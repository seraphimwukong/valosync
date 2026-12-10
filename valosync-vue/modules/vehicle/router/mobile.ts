import type { MobileRoute } from '@packages/utils'

/**
 * 移动端扁平路由（纯数据，只允许 import type）
 * 修改后执行 pnpm gen:mobile 生成 platform/mobile/src/pages.json 与包装页
 */
export const mobileRoutes: MobileRoute[] = [
  {
    path: 'list',
    view: 'VehicleList',
    style: { navigationBarTitleText: '车辆', enablePullDownRefresh: true },
  },
  { path: 'detail', view: 'VehicleDetail', style: { navigationBarTitleText: '车辆详情' } },
]
