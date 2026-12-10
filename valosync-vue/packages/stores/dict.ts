/**
 * 字典 store（跨端）：加载器由平台/模块注入（一般为 base-system 的字典接口），带并发去重与缓存
 */
import { defineStore } from 'pinia'
import type { DictItem } from '@packages/utils'

export type DictLoader = (type: string) => Promise<DictItem[]>

let loader: DictLoader | null = null

export function configureDictLoader(fn: DictLoader | null): void {
  loader = fn
}

const pending = new Map<string, Promise<DictItem[]>>()

export const useDictStore = defineStore('vs-dict', {
  state: () => ({
    cache: {} as Record<string, DictItem[]>,
  }),
  actions: {
    /** 本地注册（离线兜底 / 前端枚举） */
    register(type: string, items: DictItem[]) {
      this.cache[type] = items
    },
    async load(type: string, force = false): Promise<DictItem[]> {
      if (!force && this.cache[type]) return this.cache[type]
      if (!loader) return this.cache[type] ?? []
      if (!pending.has(type)) {
        pending.set(
          type,
          loader(type)
            .then((items) => (this.cache[type] = items))
            .finally(() => pending.delete(type))
        )
      }
      return pending.get(type)!
    },
    clear() {
      this.cache = {}
    },
  },
})
