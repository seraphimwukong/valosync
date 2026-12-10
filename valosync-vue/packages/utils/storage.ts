/**
 * 安全存储：VITE_APP_ENCRYPT_STORAGE=true 时 AES-GCM 加密后写入
 * backend 与 key 由平台注入（web: sessionStorage；mobile: uni storage 适配器），本文件不读 env。
 */
import { aesGcmDecrypt, aesGcmEncrypt } from './crypto'
import type { StorageLike } from './types'

export interface SecureStorageOptions {
  backend: StorageLike
  encrypt: boolean
  /** 加密口令（建议用会话级随机值 + 设备指纹派生，切勿写死在代码中） */
  key?: string
  prefix?: string
}

export interface SecureStorage {
  get(name: string): Promise<string | null>
  set(name: string, value: string): Promise<void>
  remove(name: string): void
}

export function createSecureStorage(opts: SecureStorageOptions): SecureStorage {
  const prefix = opts.prefix ?? 'vs:'
  const useEnc = opts.encrypt && !!opts.key
  return {
    async get(name) {
      const raw = opts.backend.getItem(prefix + name)
      if (raw === null) return null
      if (!useEnc) return raw
      try {
        return await aesGcmDecrypt(raw, opts.key!)
      } catch {
        opts.backend.removeItem(prefix + name)
        return null
      }
    },
    async set(name, value) {
      opts.backend.setItem(prefix + name, useEnc ? await aesGcmEncrypt(value, opts.key!) : value)
    },
    remove(name) {
      opts.backend.removeItem(prefix + name)
    },
  }
}

/** 内存存储（SSR / 测试 / 未注入时兜底） */
export function createMemoryStorage(): StorageLike {
  const m = new Map<string, string>()
  return {
    getItem: (k) => m.get(k) ?? null,
    setItem: (k, v) => void m.set(k, v),
    removeItem: (k) => void m.delete(k),
  }
}
