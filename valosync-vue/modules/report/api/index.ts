/** 报表管理接口存根 */
import { http } from '@packages/api-client'
import type { PageResult } from '@packages/utils'

export interface ReportMeta {
  id: string
  name: string
  updatedAt: string
}

export const getReportPage = (params: { pageNo: number; pageSize: number }) =>
  http.get<PageResult<ReportMeta>>('/report/page', params)
/** 数据集：联调后替换 DEMO_DATA_SOURCES */
export const getDataset = (key: string, params?: Record<string, unknown>) =>
  http.get<Record<string, unknown>[]>(`/report/dataset/${key}`, params)
