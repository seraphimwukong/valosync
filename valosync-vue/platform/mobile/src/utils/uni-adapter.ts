/**
 * Mobile 专用：uni.request / uni.uploadFile / uni.downloadFile 适配 @packages/api-client，
 * 以及 uni storage 适配 StorageLike（小程序 / App 均可用）
 */
import type { AdapterRequest, AdapterResponse, HttpAdapter } from '@packages/api-client'
import { HttpError } from '@packages/api-client'
import type { StorageLike } from '@packages/utils'

export const uniAdapter: HttpAdapter = (req: AdapterRequest) =>
  new Promise<AdapterResponse>((resolve, reject) => {
    const fail = (err: { errMsg?: string }) =>
      reject(new HttpError(err.errMsg?.includes('timeout') ? 'timeout' : 'network', 0))

    if (req.file) {
      const file = req.file.data as { path?: string } | string
      uni.uploadFile({
        url: req.url,
        filePath: typeof file === 'string' ? file : (file.path ?? ''),
        name: 'file',
        header: req.headers,
        timeout: req.timeout,
        success: (res) => {
          let data: unknown = res.data
          try {
            data = JSON.parse(res.data)
          } catch {
            /* 原样 */
          }
          resolve({ status: res.statusCode, data })
        },
        fail,
      })
      return
    }

    if (req.responseType === 'blob') {
      uni.downloadFile({
        url: req.url,
        header: req.headers,
        timeout: req.timeout,
        success: (res) => resolve({ status: res.statusCode, data: res.tempFilePath }),
        fail,
      })
      return
    }

    uni.request({
      url: req.url,
      method: req.method,
      header: req.headers,
      data:
        typeof req.body === 'string'
          ? JSON.parse(req.body)
          : (req.body as UniApp.RequestOptions['data']),
      timeout: req.timeout,
      success: (res) =>
        resolve({
          status: res.statusCode,
          data: res.data,
          headers: res.header as Record<string, string>,
        }),
      fail,
    })
  })

export const uniStorage: StorageLike = {
  getItem: (k) => {
    const v = uni.getStorageSync(k) as string
    return v === '' ? null : v
  },
  setItem: (k, v) => uni.setStorageSync(k, v),
  removeItem: (k) => uni.removeStorageSync(k),
}
