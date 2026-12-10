/** 仓储管理 接口存根：统一经 @packages/api-client */
import { http } from '@packages/api-client'
import type { PageResult } from '@packages/utils'

export interface PageQuery {
  pageNo: number
  pageSize: number
  [key: string]: unknown
}

export const getInboundPage = (params: PageQuery) =>
  http.get<PageResult<Record<string, unknown>>>('/wms/inbound/page', params)
export const getOutboundPage = (params: PageQuery) =>
  http.get<PageResult<Record<string, unknown>>>('/wms/outbound/page', params)
export const getStockPage = (params: PageQuery) =>
  http.get<PageResult<Record<string, unknown>>>('/wms/stock/page', params)
