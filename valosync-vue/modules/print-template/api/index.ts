/** 打印模板 接口存根：统一经 @packages/api-client */
import { http } from '@packages/api-client'
import type { PageResult } from '@packages/utils'

export interface PageQuery {
  pageNo: number
  pageSize: number
  [key: string]: unknown
}

export const getTemplatePage = (params: PageQuery) =>
  http.get<PageResult<Record<string, unknown>>>('/print/template/page', params)
export const getTemplate = (params?: Record<string, unknown>) =>
  http.get<unknown>('/print/template/get', params)
