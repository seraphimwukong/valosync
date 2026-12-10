/** 报表设计接口存根：首版 schema 暂存 localStorage，联调后改为后端持久化 */
import { http } from '@packages/api-client'
import type { ReportSchema } from '@packages/lowcode-engine'

export const saveReportSchema = (id: string, schema: ReportSchema) =>
  http.put<void>('/report/design/schema', { id, schema })
export const getReportSchema = (id: string) =>
  http.get<ReportSchema>('/report/design/schema', { id })
