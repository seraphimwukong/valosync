/**
 * 加解密封装：AES-GCM / RSA-OAEP / HMAC-SHA256 / 随机数
 *
 * - 优先使用 WebCrypto（浏览器、uni H5、App-vue 的 WebView）
 * - 小程序 / App-nvue 等无 crypto.subtle 的环境：在 platform/mobile 启动时调用
 *   `setCryptoProvider()` 注入降级实现（如基于 sm-crypto / jsencrypt / crypto-js 的适配器），
 *   本包不直接依赖这些库，也不调用 uni API。
 * - 安全约束：所有密钥只通过函数参数传入，本文件不读取 import.meta.env，也不持有任何密钥。
 */

export interface CryptoProvider {
  aesGcmEncrypt(plain: string, key: string): Promise<string>
  aesGcmDecrypt(cipher: string, key: string): Promise<string>
  rsaOaepEncrypt(plain: string, publicKeyPem: string): Promise<string>
  hmacSha256Hex(message: string, secret: string): Promise<string>
  randomBytes(len: number): Uint8Array
}

let provider: CryptoProvider | null = null

/** 注入降级实现（mobile 小程序端） */
export function setCryptoProvider(p: CryptoProvider | null): void {
  provider = p
}

// 惰性创建：部分小程序运行时没有 TextEncoder，模块加载阶段不能直接实例化
const encode = (s: string) => new TextEncoder().encode(s)
const decode = (b: ArrayBuffer) => new TextDecoder().decode(b)

function subtle(): SubtleCrypto {
  const s = globalThis.crypto?.subtle
  if (!s)
    throw new Error('[crypto] 当前环境不支持 WebCrypto，请调用 setCryptoProvider() 注入降级实现')
  return s
}

export function bytesToBase64(bytes: Uint8Array): string {
  let bin = ''
  for (const b of bytes) bin += String.fromCharCode(b)
  return btoa(bin)
}

export function base64ToBytes(b64: string): Uint8Array<ArrayBuffer> {
  const bin = atob(b64)
  const out = new Uint8Array(bin.length)
  for (let i = 0; i < bin.length; i++) out[i] = bin.charCodeAt(i)
  return out
}

const toHex = (buf: ArrayBuffer) =>
  [...new Uint8Array(buf)].map((b) => b.toString(16).padStart(2, '0')).join('')

export function randomBytes(len: number): Uint8Array<ArrayBuffer> {
  if (provider) return new Uint8Array(provider.randomBytes(len))
  const out = new Uint8Array(len)
  globalThis.crypto.getRandomValues(out)
  return out
}

/** 随机字符串（默认 16 位，用于 X-Nonce） */
export function randomString(len = 16): string {
  const chars = 'ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnpqrstuvwxyz23456789'
  return [...randomBytes(len)].map((b) => chars[b % chars.length]).join('')
}

/** 由任意口令派生 256 位 AES key（SHA-256） */
async function aesKey(key: string): Promise<CryptoKey> {
  const hash = await subtle().digest('SHA-256', encode(key))
  return subtle().importKey('raw', hash, 'AES-GCM', false, ['encrypt', 'decrypt'])
}

/** AES-GCM 加密，返回 base64(iv[12] + cipher) */
export async function aesGcmEncrypt(plain: string, key: string): Promise<string> {
  if (provider) return provider.aesGcmEncrypt(plain, key)
  const iv = randomBytes(12)
  const cipher = await subtle().encrypt({ name: 'AES-GCM', iv }, await aesKey(key), encode(plain))
  const out = new Uint8Array(iv.length + cipher.byteLength)
  out.set(iv)
  out.set(new Uint8Array(cipher), iv.length)
  return bytesToBase64(out)
}

export async function aesGcmDecrypt(cipher: string, key: string): Promise<string> {
  if (provider) return provider.aesGcmDecrypt(cipher, key)
  const all = base64ToBytes(cipher)
  const plain = await subtle().decrypt(
    { name: 'AES-GCM', iv: all.slice(0, 12) },
    await aesKey(key),
    all.slice(12)
  )
  return decode(plain)
}

function pemToDer(pem: string): Uint8Array<ArrayBuffer> {
  return base64ToBytes(pem.replace(/-----(BEGIN|END) PUBLIC KEY-----|\s/g, ''))
}

/** RSA-OAEP(SHA-256) 公钥加密敏感字段（密码/身份证/手机号），公钥由后端下发，通过参数传入 */
export async function rsaOaepEncrypt(plain: string, publicKeyPem: string): Promise<string> {
  if (provider) return provider.rsaOaepEncrypt(plain, publicKeyPem)
  const key = await subtle().importKey(
    'spki',
    pemToDer(publicKeyPem),
    { name: 'RSA-OAEP', hash: 'SHA-256' },
    false,
    ['encrypt']
  )
  return bytesToBase64(
    new Uint8Array(await subtle().encrypt({ name: 'RSA-OAEP' }, key, encode(plain)))
  )
}

/** HMAC-SHA256，返回小写 hex */
export async function hmacSha256Hex(message: string, secret: string): Promise<string> {
  if (provider) return provider.hmacSha256Hex(message, secret)
  const key = await subtle().importKey(
    'raw',
    encode(secret),
    { name: 'HMAC', hash: 'SHA-256' },
    false,
    ['sign']
  )
  return toHex(await subtle().sign('HMAC', key, encode(message)))
}
