/** 双端共享类型 */

/** 移动端扁平路由（modules/<m>/router/mobile.ts），由 scripts/gen-mobile-pages.mjs 生成 pages.json */
export interface MobileRoute {
  /** 相对路径，最终页面为 pages/<module>/<path> */
  path: string
  /** modules/<m>/views/mobile/<view>.vue 的文件名（不含扩展名） */
  view: string
  /** uni pages.json 的 style */
  style?: {
    navigationBarTitleText?: string
    enablePullDownRefresh?: boolean
    navigationStyle?: 'default' | 'custom'
    [key: string]: unknown
  }
}

/** 字典项 */
export interface DictItem {
  label: string
  value: string | number
  /** element-plus tag type / 颜色 */
  type?: string
}

/** 统一分页结构 */
export interface PageResult<T> {
  list: T[]
  total: number
}

/** 存储适配器：web 用 sessionStorage/localStorage，mobile 注入 uni.getStorageSync 包装 */
export interface StorageLike {
  getItem(key: string): string | null
  setItem(key: string, value: string): void
  removeItem(key: string): void
}

/** 模块语言包结构 */
export type LocaleMessages = Record<string, unknown>
