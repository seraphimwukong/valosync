/** 默认适配器：fetch（Web / uni H5 / App-vue） */
import type { AdapterRequest, AdapterResponse, HttpAdapter } from './types'
import { HttpError } from './types'

export const fetchAdapter: HttpAdapter = async (req: AdapterRequest): Promise<AdapterResponse> => {
  const ctrl = new AbortController()
  const timer = setTimeout(() => ctrl.abort(), req.timeout)
  let body: BodyInit | undefined
  if (req.file) {
    const fd = new FormData()
    fd.append('file', req.file.data as Blob, req.file.name)
    body = fd
  } else if (req.body !== undefined) {
    body = req.body as BodyInit
  }
  try {
    const res = await fetch(req.url, {
      method: req.method,
      headers: req.headers,
      body,
      signal: ctrl.signal,
    })
    const headers = Object.fromEntries(res.headers.entries())
    if (req.responseType === 'blob' && res.ok)
      return { status: res.status, data: await res.blob(), headers }
    const text = await res.text()
    let data: unknown = text
    try {
      data = text ? JSON.parse(text) : null
    } catch {
      /* 非 JSON 原样返回 */
    }
    return { status: res.status, data, headers }
  } catch (e) {
    if ((e as Error).name === 'AbortError') throw new HttpError('timeout', 0)
    throw new HttpError('network', 0)
  } finally {
    clearTimeout(timer)
  }
}
