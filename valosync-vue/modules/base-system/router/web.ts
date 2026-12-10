import type { RouteRecordRaw } from 'vue-router'

/**
 * Web 路由：页面一律 () => import() 异步加载
 * meta.layout === false 的路由由 platform 挂在根级（不套 Layout），meta.public 表示免登录
 */
export const webRoutes: RouteRecordRaw[] = [
  {
    path: '/login',
    name: 'login',
    component: () => import('@modules/base-system/views/web/LoginPage.vue'),
    meta: { title: 'baseSystem.login.title', layout: false, public: true, hidden: true },
  },
  {
    path: '/system',
    name: 'baseSystem',
    redirect: '/system/user',
    meta: { title: 'baseSystem.menu.root', icon: 'Setting' },
    children: [
      {
        path: 'user',
        name: 'baseSystemUser',
        component: () => import('@modules/base-system/views/web/UserList.vue'),
        meta: { title: 'baseSystem.menu.user', permission: 'sys:user:list' },
      },
      {
        path: 'role',
        name: 'baseSystemRole',
        component: () => import('@modules/base-system/views/web/RoleList.vue'),
        meta: { title: 'baseSystem.menu.role', permission: 'sys:role:list' },
      },
      {
        path: 'menu',
        name: 'baseSystemMenu',
        component: () => import('@modules/base-system/views/web/MenuList.vue'),
        meta: { title: 'baseSystem.menu.menu', permission: 'sys:menu:list' },
      },
      {
        path: 'dict',
        name: 'baseSystemDict',
        component: () => import('@modules/base-system/views/web/DictList.vue'),
        meta: { title: 'baseSystem.menu.dict', permission: 'sys:dict:list' },
      },
    ],
  },
]
