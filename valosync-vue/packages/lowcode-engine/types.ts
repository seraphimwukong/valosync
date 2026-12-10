import type { Component, VNode } from 'vue'

export type NodeType = 'table' | 'chart' | 'text' | 'form-item'

/** 画布节点（绝对定位，z 为层级） */
export interface SchemaNode {
  id: string
  type: NodeType
  x: number
  y: number
  w: number
  h: number
  z: number
  props: Record<string, unknown>
}

/** 报表 schema：report-design 保存 → report 渲染出图 */
export interface ReportSchema {
  version: 1
  nodes: SchemaNode[]
  updatedAt?: string
}

/** 节点渲染组件约定的 props */
export interface NodeRendererProps {
  node: SchemaNode
  rows: Record<string, unknown>[]
}

export interface RenderContext {
  /** 数据源：key 对应 node.props.dataSource */
  data?: Record<string, Record<string, unknown>[]>
  /** 覆盖默认渲染器（如 report 模块用 ECharts 替换 chart） */
  renderers?: Partial<Record<NodeType, Component>>
  /** 画布宽高（不传按节点自动计算） */
  width?: number
  height?: number
}

/** 渲染器接口：首版为占位实现，可替换为芋道 yudao-vue 的真实渲染器 */
export interface LowcodeRenderer {
  render(schema: ReportSchema, context?: RenderContext): VNode
}

/** 属性面板字段描述 */
export interface PropField {
  key: string
  label: string
  kind: 'text' | 'number' | 'select' | 'color' | 'switch'
  options?: { label: string; value: string }[]
}

export interface MaterialDef {
  type: NodeType
  label: string
  icon: string
  size: { w: number; h: number }
  defaultProps: Record<string, unknown>
  fields: PropField[]
}

/** 芋道 form-create 风格的表单 schema（最小子集，占位） */
export interface FormRule {
  type: 'input' | 'select' | 'number' | 'textarea'
  field: string
  title: string
  value?: unknown
  options?: { label: string; value: string | number }[]
}
