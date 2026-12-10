import type { RouteRecordRaw } from 'vue-router'

/** Web 路由：页面一律 () => import() 异步加载 */
export const webRoutes: RouteRecordRaw[] = [
  {
    path: '/print-template',
    name: 'printTemplate',
    redirect: '/print-template/list',
    meta: { title: 'printTemplate.menu.root', icon: 'Printer' },
    children: [
      {
        path: 'list',
        name: 'printTemplateList',
        component: () => import('@modules/print-template/views/web/TemplateList.vue'),
        meta: { title: 'printTemplate.menu.list', permission: 'print-template:list:query' },
      },
      {
        path: 'preview',
        name: 'printTemplatePreview',
        component: () => import('@modules/print-template/views/web/TemplatePreview.vue'),
        meta: { title: 'printTemplate.menu.preview', permission: 'print-template:preview:query' },
      },
    ],
  },
]
