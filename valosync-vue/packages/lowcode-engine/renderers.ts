/**
 * 默认节点渲染器（纯 h()，不依赖 el-* / echarts，双端可用）
 * 业务模块可通过 RenderContext.renderers 覆盖（例如 report 用 ECharts 渲染 chart）
 */
import { defineComponent, h, type Component, type PropType } from 'vue'
import type { NodeType, SchemaNode } from './types'

const nodeProps = {
  node: { type: Object as PropType<SchemaNode>, required: true as const },
  rows: { type: Array as PropType<Record<string, unknown>[]>, default: () => [] },
}

const str = (v: unknown, d = '') => (v === undefined || v === null ? d : String(v))

export const TextRenderer = defineComponent({
  name: 'LcText',
  props: nodeProps,
  setup(p) {
    return () =>
      h(
        'div',
        {
          style: {
            fontSize: `${Number(p.node.props.fontSize ?? 14)}px`,
            color: str(p.node.props.color, '#303133'),
            textAlign: str(p.node.props.align, 'left'),
            fontWeight: p.node.props.bold ? 600 : 400,
            lineHeight: 1.4,
            width: '100%',
          },
        },
        str(p.node.props.text)
      )
  },
})

export const TableRenderer = defineComponent({
  name: 'LcTable',
  props: nodeProps,
  setup(p) {
    return () => {
      const cols = str(p.node.props.columns)
        .split(',')
        .map((c) => c.trim())
        .filter(Boolean)
      const columns = cols.length ? cols : Object.keys(p.rows[0] ?? {})
      const cell = {
        border: '1px solid #ebeef5',
        padding: '4px 8px',
        fontSize: '12px',
        textAlign: 'left' as const,
      }
      return h('div', { style: { width: '100%', height: '100%', overflow: 'auto' } }, [
        p.node.props.title
          ? h('div', { style: { fontWeight: 600, marginBottom: '4px' } }, str(p.node.props.title))
          : null,
        h('table', { style: { borderCollapse: 'collapse', width: '100%' } }, [
          h(
            'thead',
            h(
              'tr',
              columns.map((c) => h('th', { style: { ...cell, background: '#f5f7fa' } }, c))
            )
          ),
          h(
            'tbody',
            p.rows.map((r) =>
              h(
                'tr',
                columns.map((c) => h('td', { style: cell }, str(r[c])))
              )
            )
          ),
        ]),
      ])
    }
  },
})

/** 轻量 SVG 图表（占位，report 模块用 ECharts 覆盖） */
export const ChartRenderer = defineComponent({
  name: 'LcChart',
  props: nodeProps,
  setup(p) {
    return () => {
      const {
        xField = 'x',
        yField = 'y',
        chartType = 'bar',
        color = '#409eff',
        title,
      } = p.node.props as Record<string, string>
      const W = 400
      const H = 200
      const pad = 28
      const vals = p.rows.map((r) => Number(r[yField]) || 0)
      const max = Math.max(1, ...vals)
      const step = (W - pad * 2) / Math.max(1, vals.length)
      const pt = (v: number, i: number) =>
        [pad + step * i + step / 2, H - pad - ((H - pad * 2) * v) / max] as const
      const marks =
        chartType === 'line'
          ? [
              h('polyline', {
                points: vals.map((v, i) => pt(v, i).join(',')).join(' '),
                fill: 'none',
                stroke: color,
                'stroke-width': 2,
              }),
            ]
          : vals.map((v, i) => {
              const [x, y] = pt(v, i)
              return h('rect', {
                x: x - step * 0.3,
                y,
                width: step * 0.6,
                height: H - pad - y,
                fill: color,
                rx: 2,
              })
            })
      const labels = p.rows.map((r, i) =>
        h(
          'text',
          { x: pt(0, i)[0], y: H - 8, 'font-size': 11, 'text-anchor': 'middle', fill: '#909399' },
          str(r[xField])
        )
      )
      return h(
        'div',
        { style: { width: '100%', height: '100%', display: 'flex', flexDirection: 'column' } },
        [
          title ? h('div', { style: { fontWeight: 600, fontSize: '13px' } }, title) : null,
          h(
            'svg',
            {
              viewBox: `0 0 ${W} ${H}`,
              preserveAspectRatio: 'none',
              style: { flex: 1, width: '100%' },
            },
            [
              h('line', { x1: pad, y1: H - pad, x2: W - pad, y2: H - pad, stroke: '#dcdfe6' }),
              ...marks,
              ...labels,
            ]
          ),
        ]
      )
    }
  },
})

export const FormItemRenderer = defineComponent({
  name: 'LcFormItem',
  props: nodeProps,
  setup(p) {
    return () =>
      h(
        'label',
        {
          style: {
            display: 'flex',
            alignItems: 'center',
            gap: '8px',
            width: '100%',
            fontSize: '13px',
          },
        },
        [
          h('span', { style: { whiteSpace: 'nowrap', color: '#606266' } }, str(p.node.props.label)),
          h('input', {
            name: str(p.node.props.field),
            placeholder: str(p.node.props.placeholder),
            style: {
              flex: 1,
              height: '28px',
              border: '1px solid #dcdfe6',
              borderRadius: '4px',
              padding: '0 8px',
            },
          }),
        ]
      )
  },
})

export const DEFAULT_RENDERERS: Record<NodeType, Component> = {
  text: TextRenderer,
  table: TableRenderer,
  chart: ChartRenderer,
  'form-item': FormItemRenderer,
}
