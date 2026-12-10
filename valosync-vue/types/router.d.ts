import 'vue-router'

declare module 'vue-router' {
  interface RouteMeta {
    /** i18n key */
    title?: string
    /** @element-plus/icons-vue 图标名 */
    icon?: string
    /** 权限码，配合 usePermission */
    permission?: string
    /** false：不套 BasicLayout（挂根级） */
    layout?: boolean
    /** 免登录 */
    public?: boolean
    /** 不在菜单显示 */
    hidden?: boolean
  }
}

export {}
