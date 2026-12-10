/**
 * Web 路由：模块 asyncRoutes 聚合
 *  - meta.layout === false（如登录页）挂在根级
 *  - 其余挂在 BasicLayout 下，菜单由 menuRoutes 生成
 */
import { createRouter, createWebHistory, type RouteRecordRaw } from 'vue-router'
import { asyncRoutes } from '@/modules'
import { setupGuard } from '@/router/guard'

const standalone = asyncRoutes.filter((r) => r.meta?.layout === false)
export const menuRoutes = asyncRoutes.filter((r) => r.meta?.layout !== false)

const routes: RouteRecordRaw[] = [
  ...standalone,
  {
    path: '/',
    name: 'root',
    component: () => import('@/layout/BasicLayout.vue'),
    redirect: '/home',
    children: [
      {
        path: 'home',
        name: 'home',
        component: () => import('@/views/HomePage.vue'),
        meta: { title: 'common.home', icon: 'HomeFilled' },
      },
      ...menuRoutes,
    ],
  },
  {
    path: '/:pathMatch(.*)*',
    name: 'notFound',
    component: () => import('@/views/NotFound.vue'),
    meta: { public: true, hidden: true },
  },
]

export const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes,
  scrollBehavior: () => ({ top: 0 }),
})

setupGuard(router)
