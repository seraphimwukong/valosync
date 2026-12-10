/** 油料管理 接口存根：统一经 @packages/api-client */
import { http } from '@packages/api-client'
import type { PageResult } from '@packages/utils'

export interface PageQuery {
  pageNo: number
  pageSize: number
  [key: string]: unknown
}

export const getFuelRecordPage = (params: PageQuery) =>
  http.get<PageResult<Record<string, unknown>>>('/fuel/record/page', params)
export const createFuelRecord = (data: Record<string, unknown>) =>
  http.post<unknown>('/fuel/record', data)
