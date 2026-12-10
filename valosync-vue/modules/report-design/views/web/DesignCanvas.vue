<template>
  <div class="designer">
    <!-- 顶部：保存 / 预览 / 清空 -->
    <header class="designer__toolbar">
      <strong>{{ t('reportDesign.menu.canvas') }}</strong>
      <div class="designer__actions">
        <el-button :disabled="!selected" @click="changeZ(1)">{{
          t('reportDesign.bringForward')
        }}</el-button>
        <el-button :disabled="!selected" @click="changeZ(-1)">{{
          t('reportDesign.sendBackward')
        }}</el-button>
        <el-button :disabled="!selected" type="danger" plain @click="removeSelected">{{
          t('common.delete')
        }}</el-button>
        <el-divider direction="vertical" />
        <el-button @click="clear">{{ t('common.clear') }}</el-button>
        <el-button @click="previewVisible = true">{{ t('common.preview') }}</el-button>
        <el-button type="primary" @click="save">{{ t('common.save') }}</el-button>
        <el-button link type="primary" @click="router.push('/report/view')">{{
          t('reportDesign.openReport')
        }}</el-button>
      </div>
    </header>

    <div class="designer__body">
      <!-- 左侧：物料 -->
      <aside class="designer__materials">
        <div class="panel-title">{{ t('reportDesign.materials') }}</div>
        <div
          v-for="m in MATERIALS"
          :key="m.type"
          class="material"
          draggable="true"
          @dragstart="onMaterialDragStart($event, m.type)"
          @dblclick="addNode(m.type, 40, 40)"
        >
          <span class="material__icon">{{ m.icon }}</span>{{ m.label }}
        </div>
      </aside>

      <!-- 中间：画布（拖入 / 选中 / 移动 / 缩放 / 删除 / 层级） -->
      <main class="designer__stage" @dragover.prevent @drop="onDrop">
        <div
          ref="canvasRef"
          class="canvas"
          tabindex="0"
          @mousedown.self="selectedId = ''"
          @keydown.delete="removeSelected"
        >
          <div v-if="!schema.nodes.length" class="canvas__hint">
            {{ t('reportDesign.dropHint') }}
          </div>
          <div
            v-for="n in schema.nodes"
            :key="n.id"
            class="node"
            :class="{ 'node--active': n.id === selectedId }"
            :style="{
              left: `${n.x}px`,
              top: `${n.y}px`,
              width: `${n.w}px`,
              height: `${n.h}px`,
              zIndex: n.z,
            }"
            @mousedown.stop="startMove($event, n)"
          >
            <component
              :is="DEFAULT_RENDERERS[n.type]"
              :node="n"
              :rows="rowsOf(n)"
              class="node__content"
            />
            <span
              v-if="n.id === selectedId"
              class="node__resize"
              @mousedown.stop="startResize($event, n)"
            />
          </div>
        </div>
      </main>

      <!-- 右侧：属性面板 -->
      <aside class="designer__props">
        <div class="panel-title">{{ t('reportDesign.props') }}</div>
        <template v-if="selected && material">
          <el-form label-width="88px" size="small">
            <el-divider content-position="left">{{ t('reportDesign.layout') }}</el-divider>
            <el-form-item v-for="k in LAYOUT_KEYS" :key="k" :label="k.toUpperCase()">
              <el-input-number
                v-model="selected[k]"
                :min="k === 'z' ? 0 : 0"
                controls-position="right"
              />
            </el-form-item>
            <el-divider content-position="left">{{ material.label }}</el-divider>
            <el-form-item v-for="f in material.fields" :key="f.key" :label="f.label">
              <el-input v-if="f.kind === 'text'" v-model="selected.props[f.key] as string" />
              <el-input-number
                v-else-if="f.kind === 'number'"
                v-model="selected.props[f.key] as number"
                controls-position="right"
              />
              <el-color-picker
                v-else-if="f.kind === 'color'"
                v-model="selected.props[f.key] as string"
              />
              <el-switch
                v-else-if="f.kind === 'switch'"
                v-model="selected.props[f.key] as boolean"
              />
              <el-select v-else-if="f.kind === 'select'" v-model="selected.props[f.key] as string">
                <el-option
                  v-for="o in f.options"
                  :key="o.value"
                  :label="o.label"
                  :value="o.value"
                />
              </el-select>
            </el-form-item>
          </el-form>
        </template>
        <el-empty v-else :description="t('reportDesign.noSelection')" :image-size="80" />
      </aside>
    </div>

    <el-dialog
      v-model="previewVisible"
      :title="t('common.preview')"
      width="80%"
      top="5vh"
      destroy-on-close
    >
      <div class="preview">
        <SchemaRenderer :schema="schema" :context="{ data: DEMO_DATA_SOURCES }" />
      </div>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
  /**
   * 报表设计画布（重型 · 懒加载）
   * 左侧物料（表格/图表/文本/表单项）→ 中间画布（拖拽/选中/移动/缩放/删除/层级）→ 右侧属性面板（含数据源绑定）
   * 顶部 保存 / 预览 / 清空；数据暂存 localStorage，格式 { version: 1, nodes: [...] }，report 模块按 schema 渲染出图
   */
  import { ElMessage } from 'element-plus'
  import {
    createNodeId,
    DEFAULT_RENDERERS,
    DEMO_DATA_SOURCES,
    getMaterial,
    loadSchema,
    MATERIALS,
    maxZ,
    saveSchema,
    clearSchema,
    SchemaRenderer,
    type NodeType,
    type ReportSchema,
    type SchemaNode,
  } from '@packages/lowcode-engine'

  defineOptions({ name: 'DesignCanvas' })

  const LAYOUT_KEYS = ['x', 'y', 'w', 'h', 'z'] as const
  const DRAG_MIME = 'application/x-valosync-material'

  const { t } = useI18n()
  const router = useRouter()
  const canvasRef = ref<HTMLElement>()
  const schema = ref<ReportSchema>(loadSchema())
  const selectedId = ref('')
  const previewVisible = ref(false)

  const selected = computed(() => schema.value.nodes.find((n) => n.id === selectedId.value))
  const material = computed(() => (selected.value ? getMaterial(selected.value.type) : undefined))
  const rowsOf = (n: SchemaNode) => DEMO_DATA_SOURCES[String(n.props.dataSource ?? '')] ?? []

  function addNode(type: NodeType, x: number, y: number) {
    const m = getMaterial(type)
    if (!m) return
    const node: SchemaNode = {
      id: createNodeId(),
      type,
      x: Math.max(0, Math.round(x)),
      y: Math.max(0, Math.round(y)),
      ...m.size,
      z: maxZ(schema.value.nodes) + 1,
      props: structuredClone(m.defaultProps),
    }
    schema.value.nodes.push(node)
    selectedId.value = node.id
  }

  function onMaterialDragStart(e: DragEvent, type: NodeType) {
    e.dataTransfer?.setData(DRAG_MIME, type)
  }

  function onDrop(e: DragEvent) {
    const type = e.dataTransfer?.getData(DRAG_MIME) as NodeType | undefined
    const rect = canvasRef.value?.getBoundingClientRect()
    if (!type || !rect) return
    addNode(type, e.clientX - rect.left, e.clientY - rect.top)
  }

  /** 通用拖动：移动或缩放 */
  function track(e: MouseEvent, onMove: (dx: number, dy: number) => void) {
    const sx = e.clientX
    const sy = e.clientY
    const move = (ev: MouseEvent) => onMove(ev.clientX - sx, ev.clientY - sy)
    const up = () => {
      window.removeEventListener('mousemove', move)
      window.removeEventListener('mouseup', up)
    }
    window.addEventListener('mousemove', move)
    window.addEventListener('mouseup', up)
  }

  function startMove(e: MouseEvent, n: SchemaNode) {
    selectedId.value = n.id
    canvasRef.value?.focus()
    const { x, y } = n
    track(e, (dx, dy) => {
      n.x = Math.max(0, x + dx)
      n.y = Math.max(0, y + dy)
    })
  }

  function startResize(e: MouseEvent, n: SchemaNode) {
    const { w, h } = n
    track(e, (dx, dy) => {
      n.w = Math.max(40, w + dx)
      n.h = Math.max(24, h + dy)
    })
  }

  function removeSelected() {
    schema.value.nodes = schema.value.nodes.filter((n) => n.id !== selectedId.value)
    selectedId.value = ''
  }

  /** 层级：与相邻层交换 z */
  function changeZ(dir: 1 | -1) {
    const cur = selected.value
    if (!cur) return
    const sorted = [...schema.value.nodes].sort((a, b) => a.z - b.z)
    const target = sorted[sorted.indexOf(cur) + dir]
    if (target) [cur.z, target.z] = [target.z, cur.z]
  }

  function save() {
    schema.value = saveSchema(schema.value)
    ElMessage.success(t('reportDesign.saved', { count: schema.value.nodes.length }))
  }

  function clear() {
    clearSchema()
    schema.value = { version: 1, nodes: [] }
    selectedId.value = ''
    ElMessage.info(t('reportDesign.cleared'))
  }
</script>

<style scoped>
  .designer {
    display: flex;
    flex-direction: column;
    height: calc(100vh - 100px);
    background: #fff;
    border-radius: 8px;
    overflow: hidden;
  }
  .designer__toolbar {
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding: 8px 16px;
    border-bottom: 1px solid #ebeef5;
  }
  .designer__body {
    display: flex;
    flex: 1;
    min-height: 0;
  }
  .designer__materials,
  .designer__props {
    padding: 12px;
    overflow: auto;
    background: #fafafa;
  }
  .designer__materials {
    width: 160px;
    border-right: 1px solid #ebeef5;
  }
  .designer__props {
    width: 300px;
    border-left: 1px solid #ebeef5;
  }
  .panel-title {
    margin-bottom: 12px;
    font-weight: 600;
  }
  .material {
    display: flex;
    align-items: center;
    gap: 8px;
    margin-bottom: 8px;
    padding: 8px 12px;
    background: #fff;
    border: 1px dashed #c0c4cc;
    border-radius: 6px;
    cursor: grab;
    user-select: none;
  }
  .material__icon {
    width: 20px;
    text-align: center;
    color: #409eff;
  }
  .designer__stage {
    flex: 1;
    padding: 16px;
    overflow: auto;
    background: #eef1f6;
  }
  .canvas {
    position: relative;
    width: 1000px;
    min-height: 700px;
    background:
      #fff repeating-linear-gradient(0deg, transparent 0 19px, #f2f3f5 19px 20px),
      repeating-linear-gradient(90deg, transparent 0 19px, #f2f3f5 19px 20px);
    outline: none;
  }
  .canvas__hint {
    position: absolute;
    inset: 0;
    display: flex;
    align-items: center;
    justify-content: center;
    color: #a8abb2;
    pointer-events: none;
  }
  .node {
    position: absolute;
    box-sizing: border-box;
    padding: 4px;
    border: 1px dashed transparent;
    cursor: move;
    overflow: hidden;
  }
  .node:hover {
    border-color: #a0cfff;
  }
  .node--active {
    border: 1px solid #409eff;
  }
  .node__content {
    pointer-events: none;
  }
  .node__resize {
    position: absolute;
    right: 0;
    bottom: 0;
    width: 10px;
    height: 10px;
    background: #409eff;
    cursor: nwse-resize;
  }
  .preview {
    overflow: auto;
  }
</style>
