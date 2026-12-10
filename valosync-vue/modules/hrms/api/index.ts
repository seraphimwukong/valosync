/** 人事管理 接口存根：统一经 @packages/api-client */
import { http } from '@packages/api-client'
import type { PageResult } from '@packages/utils'

export interface PageQuery {
  pageNo: number
  pageSize: number
  [key: string]: unknown
}

export const getOrgTree = (params?: Record<string, unknown>) =>
  http.get<unknown>('/hrms/org/tree', params)
export const getEmployeePage = (params: PageQuery) =>
  http.get<PageResult<Record<string, unknown>>>('/hrms/employee/page', params)
