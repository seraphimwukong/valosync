import type { RouteRecordRaw } from 'vue-router'

/** Web 路由：页面一律 () => import() 异步加载 */
export const webRoutes: RouteRecordRaw[] = [
  {
    path: '/hrms',
    name: 'hrms',
    redirect: '/hrms/org',
    meta: { title: 'hrms.menu.root', icon: 'User' },
    children: [
      {
        path: 'org',
        name: 'hrmsOrg',
        component: () => import('@modules/hrms/views/web/OrgList.vue'),
        meta: { title: 'hrms.menu.org', permission: 'hrms:org:query' },
      },
      {
        path: 'employee',
        name: 'hrmsEmployee',
        component: () => import('@modules/hrms/views/web/EmployeeList.vue'),
        meta: { title: 'hrms.menu.employee', permission: 'hrms:employee:query' },
      },
    ],
  },
]
