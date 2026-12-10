import type { RouteRecordRaw } from 'vue-router'

/**
 * 重型独立路由：画布强制 () => import() 懒加载，
 * 页面归入 module-report-design chunk，lowcode-engine 归入 lowcode-vendor，均不计入首屏
 */
export const webRoutes: RouteRecordRaw[] = [
  {
    path: '/report-design',
    name: 'reportDesign',
    redirect: '/report-design/canvas',
    meta: { title: 'reportDesign.menu.root', icon: 'EditPen' },
    children: [
      {
        path: 'canvas',
        name: 'reportDesignCanvas',
        component: () => import('@modules/report-design/views/web/DesignCanvas.vue'),
        meta: { title: 'reportDesign.menu.canvas', permission: 'report:design:edit' },
      },
    ],
  },
]
