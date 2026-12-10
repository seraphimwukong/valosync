import type { RouteRecordRaw } from 'vue-router'

/** Web 路由：页面一律 () => import() 异步加载 */
export const webRoutes: RouteRecordRaw[] = [
  {
    path: '/maintenance',
    name: 'maintenance',
    redirect: '/maintenance/work-order',
    meta: { title: 'maintenance.menu.root', icon: 'Tools' },
    children: [
      {
        path: 'work-order',
        name: 'maintenanceWorkOrder',
        component: () => import('@modules/maintenance/views/web/WorkOrderList.vue'),
        meta: { title: 'maintenance.menu.work-order', permission: 'maintenance:work-order:query' },
      },
    ],
  },
]
