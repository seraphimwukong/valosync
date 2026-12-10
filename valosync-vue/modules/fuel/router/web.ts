import type { RouteRecordRaw } from 'vue-router'

/** Web 路由：页面一律 () => import() 异步加载 */
export const webRoutes: RouteRecordRaw[] = [
  {
    path: '/fuel',
    name: 'fuel',
    redirect: '/fuel/record',
    meta: { title: 'fuel.menu.root', icon: 'Odometer' },
    children: [
      {
        path: 'record',
        name: 'fuelRecord',
        component: () => import('@modules/fuel/views/web/FuelRecordList.vue'),
        meta: { title: 'fuel.menu.record', permission: 'fuel:record:query' },
      },
    ],
  },
]
