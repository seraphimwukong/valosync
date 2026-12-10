import type { RouteRecordRaw } from 'vue-router'

/** Web 路由：页面一律 () => import() 异步加载 */
export const webRoutes: RouteRecordRaw[] = [
  {
    path: '/report',
    name: 'report',
    redirect: '/report/view',
    meta: { title: 'report.menu.root', icon: 'DataAnalysis' },
    children: [
      {
        path: 'view',
        name: 'reportView',
        component: () => import('@modules/report/views/web/ReportView.vue'),
        meta: { title: 'report.menu.view', permission: 'report:view:query' },
      },
    ],
  },
]
