/** 维修管理 接口存根：统一经 @packages/api-client */
import { http } from '@packages/api-client'
import type { PageResult } from '@packages/utils'

export interface PageQuery {
  pageNo: number
  pageSize: number
  [key: string]: unknown
}

export const getWorkOrderPage = (params: PageQuery) =>
  http.get<PageResult<Record<string, unknown>>>('/maintenance/work-order/page', params)
export const updateWorkOrderStatus = (data: Record<string, unknown>) =>
  http.put<unknown>('/maintenance/work-order/status', data)
