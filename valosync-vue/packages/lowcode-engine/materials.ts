/** 物料定义：report-design 左侧物料 + 右侧属性面板的数据来源 */
import { DATA_SOURCE_OPTIONS } from './data-sources'
import type { MaterialDef } from './types'

export const MATERIALS: MaterialDef[] = [
  {
    type: 'text',
    label: '文本',
    icon: 'T',
    size: { w: 240, h: 48 },
    defaultProps: { text: '报表标题', fontSize: 20, color: '#303133', align: 'left', bold: true },
    fields: [
      { key: 'text', label: '内容', kind: 'text' },
      { key: 'fontSize', label: '字号', kind: 'number' },
      { key: 'color', label: '颜色', kind: 'color' },
      {
        key: 'align',
        label: '对齐',
        kind: 'select',
        options: ['left', 'center', 'right'].map((v) => ({ label: v, value: v })),
      },
      { key: 'bold', label: '加粗', kind: 'switch' },
    ],
  },
  {
    type: 'table',
    label: '表格',
    icon: '▦',
    size: { w: 420, h: 220 },
    defaultProps: { title: '明细表', dataSource: 'vehicleMonthly', columns: 'month,mileage,fuel' },
    fields: [
      { key: 'title', label: '标题', kind: 'text' },
      { key: 'dataSource', label: '数据源', kind: 'select', options: DATA_SOURCE_OPTIONS },
      { key: 'columns', label: '列(逗号分隔)', kind: 'text' },
    ],
  },
  {
    type: 'chart',
    label: '图表',
    icon: '▮',
    size: { w: 420, h: 260 },
    defaultProps: {
      title: '月度里程',
      dataSource: 'vehicleMonthly',
      chartType: 'bar',
      xField: 'month',
      yField: 'mileage',
      color: '#409eff',
    },
    fields: [
      { key: 'title', label: '标题', kind: 'text' },
      { key: 'dataSource', label: '数据源', kind: 'select', options: DATA_SOURCE_OPTIONS },
      {
        key: 'chartType',
        label: '类型',
        kind: 'select',
        options: [
          { label: '柱状图', value: 'bar' },
          { label: '折线图', value: 'line' },
        ],
      },
      { key: 'xField', label: 'X 字段', kind: 'text' },
      { key: 'yField', label: 'Y 字段', kind: 'text' },
      { key: 'color', label: '颜色', kind: 'color' },
    ],
  },
  {
    type: 'form-item',
    label: '表单项',
    icon: '⌨',
    size: { w: 280, h: 40 },
    defaultProps: { label: '车牌号', placeholder: '请输入', field: 'plateNo' },
    fields: [
      { key: 'label', label: '标签', kind: 'text' },
      { key: 'field', label: '字段名', kind: 'text' },
      { key: 'placeholder', label: '占位', kind: 'text' },
    ],
  },
]

export const getMaterial = (type: string) => MATERIALS.find((m) => m.type === type)
