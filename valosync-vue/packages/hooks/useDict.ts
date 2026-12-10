/**
 * 字典 hook
 * @example const { options, labelOf } = useDict('vehicle_status')
 */
import { computed, onMounted, ref, type ComputedRef, type Ref } from 'vue'
import { useDictStore } from '@packages/stores'
import type { DictItem } from '@packages/utils'

export interface UseDictReturn {
  options: ComputedRef<DictItem[]>
  loading: Ref<boolean>
  labelOf: (value: unknown) => string
  itemOf: (value: unknown) => DictItem | undefined
  reload: () => Promise<void>
}

/**
 * @param type 字典类型
 * @param fallback 接口不可用时的本地兜底（会注册进 store）
 */
export function useDict(type: string, fallback?: DictItem[]): UseDictReturn {
  const store = useDictStore()
  const loading = ref(false)
  if (fallback && !store.cache[type]) store.register(type, fallback)

  const reload = async () => {
    loading.value = true
    try {
      await store.load(type, true)
    } catch {
      // 接口失败保留兜底数据
    } finally {
      loading.value = false
    }
  }

  onMounted(() => {
    if (!fallback) void reload()
  })

  const options = computed(() => store.cache[type] ?? [])
  const itemOf = (v: unknown) => options.value.find((i) => String(i.value) === String(v))
  return { options, loading, labelOf: (v) => itemOf(v)?.label ?? String(v ?? ''), itemOf, reload }
}
