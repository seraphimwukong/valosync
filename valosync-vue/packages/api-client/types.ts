export type HttpMethod = 'GET' | 'POST' | 'PUT' | 'DELETE'

/** 后端统一响应（valosync-django：成功 code = "00000"，错误码如 "A0230"） */
export interface ApiResponse<T = unknown> {
  code: number | string
  msg?: string
  data: T
}

/** 适配器请求（已完成 URL 拼接、签名、token 注入） */
export interface AdapterRequest {
  url: string
  method: HttpMethod
  headers: Record<string, string>
  /** JSON 字符串 / FormData / 平台文件对象 */
  body?: unknown
  timeout: number
  responseType?: 'json' | 'blob'
  /** 上传专用 */
  file?: { name: string; data: unknown }
}

export interface AdapterResponse {
  status: number
  data: unknown
  headers?: Record<string, string>
}

/** 平台网络适配器：web 默认 fetch；mobile 注入 uni.request / uni.uploadFile 实现 */
export type HttpAdapter = (req: AdapterRequest) => Promise<AdapterResponse>

export interface HttpConfig {
  baseURL: string
  timeout: number
  adapter?: HttpAdapter
  /** 签名：secret 由平台从 CI 注入的变量传入，本包不读 env */
  sign?: { enabled: boolean; secret?: string }
  getToken?: () => string | undefined
  /** 401 时刷新 token，返回是否成功；只重试一次 */
  refreshToken?: () => Promise<boolean>
  /** 刷新失败：跳登录 */
  onUnauthorized?: () => void
  /** 业务错误提示：web 注入 ElMessage，mobile 注入 uni.showToast */
  onError?: (message: string) => void
  /** 业务成功码，默认 "00000"（valosync-django 约定） */
  successCode?: number | string
}

export class HttpError extends Error {
  constructor(
    message: string,
    public status: number,
    public code?: number | string,
    public data?: unknown
  ) {
    super(message)
    this.name = 'HttpError'
  }
}
