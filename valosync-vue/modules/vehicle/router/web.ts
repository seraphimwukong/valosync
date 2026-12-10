import type { RouteRecordRaw } from 'vue-router'

/** Web 路由：页面一律 () => import() 异步加载 */
export const webRoutes: RouteRecordRaw[] = [
  {
    path: '/vehicle',
    name: 'vehicle',
    redirect: '/vehicle/list',
    meta: { title: 'vehicle.menu.root', icon: 'Van' },
    children: [
      {
        path: 'list',
        name: 'vehicleList',
        component: () => import('@modules/vehicle/views/web/VehicleList.vue'),
        meta: { title: 'vehicle.menu.list', permission: 'vehicle:info:query' },
      },
    ],
  },
]
