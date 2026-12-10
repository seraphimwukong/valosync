import type { RouteRecordRaw } from 'vue-router'

/** Web 路由：页面一律 () => import() 异步加载 */
export const webRoutes: RouteRecordRaw[] = [
  {
    path: '/wms',
    name: 'wms',
    redirect: '/wms/inbound',
    meta: { title: 'wms.menu.root', icon: 'Box' },
    children: [
      {
        path: 'inbound',
        name: 'wmsInbound',
        component: () => import('@modules/wms/views/web/InboundList.vue'),
        meta: { title: 'wms.menu.inbound', permission: 'wms:inbound:query' },
      },
      {
        path: 'outbound',
        name: 'wmsOutbound',
        component: () => import('@modules/wms/views/web/OutboundList.vue'),
        meta: { title: 'wms.menu.outbound', permission: 'wms:outbound:query' },
      },
      {
        path: 'stock',
        name: 'wmsStock',
        component: () => import('@modules/wms/views/web/StockList.vue'),
        meta: { title: 'wms.menu.stock', permission: 'wms:stock:query' },
      },
    ],
  },
]
