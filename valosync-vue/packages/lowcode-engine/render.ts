/**
 * 渲染器：render(schema, context) → VNode
 *
 * 替换为芋道真实渲染器的方式：
 *  1. 表单：安装 yudao-vue 使用的 @form-create/element-ui，在 RenderForm 中改为
 *     `h(formCreate.$form(), { rule: schema, option })`，FormRule 与 form-create rule 字段已对齐（type/field/title/value/options）
 *  2. 报表：实现 LowcodeRenderer 接口并在业务模块通过 RenderContext.renderers 注入
 */
import { defineComponent, h, type PropType, type VNode } from 'vue'
import { DEFAULT_RENDERERS } from './renderers'
import type { FormRule, LowcodeRenderer, RenderContext, ReportSchema } from './types'

export function render(schema: ReportSchema, context: RenderContext = {}): VNode {
  const renderers = { ...DEFAULT_RENDERERS, ...context.renderers }
  const nodes = [...schema.nodes].sort((a, b) => a.z - b.z)
  const width = context.width ?? Math.max(600, ...nodes.map((n) => n.x + n.w + 20))
  const height = context.height ?? Math.max(400, ...nodes.map((n) => n.y + n.h + 20))
  return h(
    'div',
    {
      class: 'lc-render',
      style: {
        position: 'relative',
        width: `${width}px`,
        height: `${height}px`,
        background: '#fff',
      },
    },
    nodes.map((n) =>
      h(
        'div',
        {
          key: n.id,
          class: ['lc-node', `lc-node--${n.type}`],
          style: {
            position: 'absolute',
            left: `${n.x}px`,
            top: `${n.y}px`,
            width: `${n.w}px`,
            height: `${n.h}px`,
            zIndex: n.z,
          },
        },
        [
          h(renderers[n.type], {
            node: n,
            rows: context.data?.[String(n.props.dataSource ?? '')] ?? [],
          }),
        ]
      )
    )
  )
}

/** 引擎对象（实现 LowcodeRenderer 接口） */
export const lowcodeEngine: LowcodeRenderer = { render }

/** 组件形式 */
export const SchemaRenderer = defineComponent({
  name: 'SchemaRenderer',
  props: {
    schema: { type: Object as PropType<ReportSchema>, required: true },
    context: { type: Object as PropType<RenderContext>, default: () => ({}) },
  },
  setup(p) {
    return () => render(p.schema, p.context)
  },
})

/** 芋道表单 schema 占位渲染器 */
export const RenderForm = defineComponent({
  name: 'RenderForm',
  props: {
    schema: { type: Array as PropType<FormRule[]>, required: true },
    modelValue: { type: Object as PropType<Record<string, unknown>>, default: () => ({}) },
  },
  emits: ['update:modelValue'],
  setup(p, { emit }) {
    const update = (field: string, value: unknown) =>
      emit('update:modelValue', { ...p.modelValue, [field]: value })
    return () =>
      h(
        'form',
        { class: 'lc-form', onSubmit: (e: Event) => e.preventDefault() },
        p.schema.map((rule) =>
          h(
            'label',
            { key: rule.field, style: { display: 'flex', gap: '8px', marginBottom: '8px' } },
            [
              h('span', { style: { width: '96px' } }, rule.title),
              rule.type === 'select'
                ? h(
                    'select',
                    {
                      value: p.modelValue[rule.field] ?? rule.value,
                      onChange: (e: Event) =>
                        update(rule.field, (e.target as HTMLSelectElement).value),
                    },
                    (rule.options ?? []).map((o) => h('option', { value: o.value }, o.label))
                  )
                : h(rule.type === 'textarea' ? 'textarea' : 'input', {
                    type: rule.type === 'number' ? 'number' : 'text',
                    value: p.modelValue[rule.field] ?? rule.value ?? '',
                    onInput: (e: Event) => update(rule.field, (e.target as HTMLInputElement).value),
                  }),
            ]
          )
        )
      )
  },
})
