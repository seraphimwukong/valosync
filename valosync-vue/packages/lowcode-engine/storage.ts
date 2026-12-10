/** 报表 schema 暂存（localStorage），格式 { version: 1, nodes: [...] } */
import type { ReportSchema, SchemaNode } from './types'

export const REPORT_SCHEMA_KEY = 'valosync:report-design:schema'

interface KV {
  getItem(k: string): string | null
  setItem(k: string, v: string): void
  removeItem(k: string): void
}

const defaultStore = (): KV | undefined =>
  typeof localStorage === 'undefined' ? undefined : localStorage

export const createEmptySchema = (): ReportSchema => ({ version: 1, nodes: [] })

export function isReportSchema(v: unknown): v is ReportSchema {
  return (
    !!v &&
    typeof v === 'object' &&
    (v as ReportSchema).version === 1 &&
    Array.isArray((v as ReportSchema).nodes)
  )
}

export function loadSchema(key = REPORT_SCHEMA_KEY, store = defaultStore()): ReportSchema {
  try {
    const parsed: unknown = JSON.parse(store?.getItem(key) ?? 'null')
    return isReportSchema(parsed) ? parsed : createEmptySchema()
  } catch {
    return createEmptySchema()
  }
}

export function saveSchema(
  schema: ReportSchema,
  key = REPORT_SCHEMA_KEY,
  store = defaultStore()
): ReportSchema {
  const data: ReportSchema = {
    version: 1,
    nodes: schema.nodes,
    updatedAt: new Date().toISOString(),
  }
  store?.setItem(key, JSON.stringify(data))
  return data
}

export function clearSchema(key = REPORT_SCHEMA_KEY, store = defaultStore()): void {
  store?.removeItem(key)
}

let seq = 0
export const createNodeId = (): string => `n_${Date.now().toString(36)}_${(seq++).toString(36)}`

export const maxZ = (nodes: SchemaNode[]): number => nodes.reduce((m, n) => Math.max(m, n.z), 0)
