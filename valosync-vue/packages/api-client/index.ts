/**
 * api-client：唯一网络出口
 *  - GET / POST / PUT / DELETE / upload / download
 *  - code != successCode → onError（web: ElMessage；mobile: uni.showToast，由平台注入）
 *  - 401 → refreshToken + 重试一次 → 失败 onUnauthorized（跳登录）
 *  - 签名头 X-Timestamp / X-Nonce / X-Sign；上传改用 query 签名
 *  - baseURL / timeout 由平台从 VITE_API_BASE_URL / VITE_API_TIMEOUT 注入（dev 走 /api 代理）
 */
import { createSignHeaders, createSignQuery } from '@packages/utils'
import { fetchAdapter } from './fetch-adapter'
import {
  HttpError,
  type AdapterRequest,
  type ApiResponse,
  type HttpConfig,
  type HttpMethod,
} from './types'

export * from './types'
export { fetchAdapter }

/** 查询参数：任意普通对象（接口类型无需索引签名） */
type Params = object | undefined

/** 后端（valosync-django core/response.py）成功码 */
export const DEFAULT_SUCCESS_CODE = '00000'

let config: HttpConfig = { baseURL: '', timeout: 15000, successCode: DEFAULT_SUCCESS_CODE }

/** 平台启动时调用 */
export function setupHttp(c: HttpConfig): void {
  config = { successCode: DEFAULT_SUCCESS_CODE, ...c }
}

export function getHttpConfig(): Readonly<HttpConfig> {
  return config
}

function qs(params: Params): string {
  if (!params) return ''
  const sp = new URLSearchParams()
  for (const [k, v] of Object.entries(params as Record<string, unknown>)) {
    if (v === undefined || v === null || v === '') continue
    if (Array.isArray(v)) v.forEach((i) => sp.append(k, String(i)))
    else sp.append(k, String(v))
  }
  const s = sp.toString()
  return s ? `?${s}` : ''
}

function joinURL(base: string, path: string): string {
  if (/^https?:\/\//.test(path)) return path
  return `${base.replace(/\/$/, '')}/${path.replace(/^\//, '')}`
}

/** 签名用 path：去掉协议与域名 */
const pathOf = (url: string) => url.replace(/^https?:\/\/[^/]+/, '')

interface RequestOptions {
  method: HttpMethod
  url: string
  params?: Params
  data?: unknown
  file?: AdapterRequest['file']
  responseType?: 'json' | 'blob'
  /** 是否解包 ApiResponse.data，默认 true */
  unwrap?: boolean
  /** 401 时不走「刷新 token 重试 / 跳登录」流程（刷新接口自身必须开启，否则会等待自己造成死锁） */
  skipAuthRefresh?: boolean
}

/** 单次请求的附加选项 */
export interface RequestExtra {
  skipAuthRefresh?: boolean
}

async function buildRequest(o: RequestOptions): Promise<AdapterRequest> {
  let url = joinURL(config.baseURL, o.url) + qs(o.params)
  const headers: Record<string, string> = { Accept: 'application/json' }
  const token = config.getToken?.()
  if (token) headers.Authorization = `Bearer ${token}`
  let body: string | undefined
  if (o.data !== undefined && !o.file) {
    body = JSON.stringify(o.data)
    headers['Content-Type'] = 'application/json;charset=UTF-8'
  }
  if (config.sign?.enabled && config.sign.secret) {
    if (o.file) {
      const q = await createSignQuery({
        method: o.method,
        path: pathOf(url),
        secret: config.sign.secret,
      })
      url += (url.includes('?') ? '&' : '?') + q
    } else {
      Object.assign(
        headers,
        await createSignHeaders({
          method: o.method,
          path: pathOf(url),
          body: body ?? '',
          secret: config.sign.secret,
        })
      )
    }
  }
  return {
    url,
    method: o.method,
    headers,
    body,
    timeout: config.timeout,
    responseType: o.responseType,
    file: o.file,
  }
}

let refreshing: Promise<boolean> | null = null

async function request<T>(o: RequestOptions, retried = false): Promise<T> {
  const adapter = config.adapter ?? fetchAdapter
  let res
  try {
    res = await adapter(await buildRequest(o))
  } catch (e) {
    const err = e instanceof HttpError ? e : new HttpError('network', 0)
    config.onError?.(err.message)
    throw err
  }

  const payload = res.data as ApiResponse<T> | Blob | null
  const bizCode =
    payload && typeof payload === 'object' && 'code' in payload ? payload.code : undefined

  // 401：刷新一次并重试
  if (res.status === 401) {
    if (o.skipAuthRefresh) throw new HttpError('unauthorized', 401, bizCode, payload)
    if (!retried && config.refreshToken) {
      refreshing ??= config.refreshToken().finally(() => (refreshing = null))
      if (await refreshing) return request<T>(o, true)
    }
    config.onUnauthorized?.()
    throw new HttpError('unauthorized', 401, bizCode)
  }

  if (res.status < 200 || res.status >= 300) {
    const msg = (payload as ApiResponse)?.msg ?? `HTTP ${res.status}`
    config.onError?.(msg)
    throw new HttpError(msg, res.status, bizCode, payload)
  }

  if (o.responseType === 'blob') return payload as T
  if (bizCode !== undefined && bizCode !== config.successCode) {
    const msg = (payload as ApiResponse).msg ?? 'error'
    config.onError?.(msg)
    throw new HttpError(msg, res.status, bizCode, payload)
  }
  return (
    o.unwrap === false || bizCode === undefined ? payload : (payload as ApiResponse<T>).data
  ) as T
}

export const http = {
  get<T>(url: string, params?: Params): Promise<T> {
    return request<T>({ method: 'GET', url, params })
  },
  post<T>(url: string, data?: unknown, extra?: RequestExtra): Promise<T> {
    return request<T>({ method: 'POST', url, data, ...extra })
  },
  put<T>(url: string, data?: unknown): Promise<T> {
    return request<T>({ method: 'PUT', url, data })
  },
  /** extra.data：DELETE 请求体（令牌等敏感参数不要放 query，会进访问日志） */
  del<T>(url: string, params?: Params, extra?: RequestExtra & { data?: unknown }): Promise<T> {
    return request<T>({ method: 'DELETE', url, params, ...extra })
  },
  /** file：web 为 File/Blob；mobile 为 uni 临时文件路径，由 mobile 适配器处理 */
  upload<T>(
    url: string,
    file: File | Blob | { name: string; path: string },
    name?: string
  ): Promise<T> {
    const fileName = name ?? (file as File).name ?? (file as { name: string }).name ?? 'file'
    return request<T>({ method: 'POST', url, file: { name: fileName, data: file } })
  },
  download(url: string, params?: Params): Promise<Blob> {
    return request<Blob>({ method: 'GET', url, params, responseType: 'blob' })
  },
}

export type Http = typeof http
