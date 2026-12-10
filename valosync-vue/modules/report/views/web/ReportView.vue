<template>
  <VsPageCard :title="t('report.menu.view')">
    <template #extra>
      <span v-if="schema.updatedAt" class="muted">{{
        t('report.updatedAt', { time: formatDate(schema.updatedAt) })
      }}</span>
      <el-button @click="reload">{{ t('report.refresh') }}</el-button>
    </template>
    <el-empty v-if="!schema.nodes.length" :description="t('report.empty')">
      <el-button type="primary" @click="router.push('/report-design/canvas')">{{
        t('report.goDesign')
      }}</el-button>
    </el-empty>
    <div v-else class="report"><SchemaRenderer :schema="schema" :context="context" /></div>
  </VsPageCard>
</template>

<script setup lang="ts">
  /**
   * 按 schema 渲染出图：读取 report-design 保存的 { version: 1, nodes } → lowcode-engine.render
   * chart 节点用 ECharts 覆盖默认 SVG 渲染器（异步组件，echarts 归入 vendor-echarts，不计入首屏）
   */
  import { defineAsyncComponent } from 'vue'
  import {
    DEMO_DATA_SOURCES,
    loadSchema,
    SchemaRenderer,
    type RenderContext,
  } from '@packages/lowcode-engine'

  defineOptions({ name: 'ReportView' })

  const { t } = useI18n()
  const router = useRouter()
  const schema = ref(loadSchema())
  const context: RenderContext = {
    data: DEMO_DATA_SOURCES,
    renderers: { chart: defineAsyncComponent(() => import('./EchartsChart.vue')) },
  }
  const reload = () => (schema.value = loadSchema())
</script>

<style scoped>
  .report {
    overflow: auto;
    border: 1px solid #ebeef5;
  }
  .muted {
    margin-right: 12px;
    color: #909399;
    font-size: 12px;
  }
</style>
