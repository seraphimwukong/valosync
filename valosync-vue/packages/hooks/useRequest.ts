/**
 * 请求状态 hook：loading / error / data
 * @example const { data, loading, run } = useRequest(() => api.getPage(query))
 */
import { ref, shallowRef, type Ref, type ShallowRef } from 'vue'

export interface UseRequestReturn<T, A extends unknown[]> {
  data: ShallowRef<T | undefined>
  loading: Ref<boolean>
  error: ShallowRef<unknown>
  run: (...args: A) => Promise<T | undefined>
}

export function useRequest<T, A extends unknown[] = []>(
  fn: (...args: A) => Promise<T>
): UseRequestReturn<T, A> {
  const data = shallowRef<T>()
  const error = shallowRef<unknown>()
  const loading = ref(false)
  const run = async (...args: A) => {
    loading.value = true
    error.value = undefined
    try {
      data.value = await fn(...args)
      return data.value
    } catch (e) {
      error.value = e
      return undefined
    } finally {
      loading.value = false
    }
  }
  return { data, loading, error, run }
}
