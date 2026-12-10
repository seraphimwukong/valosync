/**
 * API 防篡改签名（与后端约定的最小集，字段名/拼接顺序联调时确认，见 README TODO）
 *
 *   X-Timestamp = 秒级时间戳（服务端校验 ±5min）
 *   X-Nonce     = 16 位随机串（服务端去重）
 *   X-Sign      = HMAC-SHA256(method + path + timestamp + nonce + body, secret)
 *
 * 文件上传（multipart）无法稳定序列化 body，改用 query 签名：body 记为空串，签名参数放 query。
 * secret 只通过参数传入，本文件不读 env。
 */
import { hmacSha256Hex, randomString } from './crypto'
import { unixSeconds } from './date'

/** 拼接分隔符：后端若约定用 \n 拼接，只改这里 */
export const SIGN_SEPARATOR = ''
export const SIGN_TIME_WINDOW_SECONDS = 300

export interface SignInput {
  method: string
  /** 不含域名的路径；GET 是否含 query 待与后端确认，默认含 */
  path: string
  body?: string
  secret: string
  timestamp?: number
  nonce?: string
}

export interface SignResult {
  'X-Timestamp': string
  'X-Nonce': string
  'X-Sign': string
}

export function buildSignString(
  method: string,
  path: string,
  timestamp: number,
  nonce: string,
  body = ''
): string {
  return [method.toUpperCase(), path, String(timestamp), nonce, body].join(SIGN_SEPARATOR)
}

export async function createSignHeaders(input: SignInput): Promise<SignResult> {
  const timestamp = input.timestamp ?? unixSeconds()
  const nonce = input.nonce ?? randomString(16)
  const sign = await hmacSha256Hex(
    buildSignString(input.method, input.path, timestamp, nonce, input.body ?? ''),
    input.secret
  )
  return { 'X-Timestamp': String(timestamp), 'X-Nonce': nonce, 'X-Sign': sign }
}

/** 上传用 query 签名：返回需追加到 URL 的 query 字符串 */
export async function createSignQuery(input: Omit<SignInput, 'body'>): Promise<string> {
  const h = await createSignHeaders({ ...input, body: '' })
  return new URLSearchParams({
    _ts: h['X-Timestamp'],
    _nonce: h['X-Nonce'],
    _sign: h['X-Sign'],
  }).toString()
}
