<template>
  <VChart class="chart" :option="option" autoresize />
</template>

<script setup lang="ts">
  /** ECharts 节点渲染器（实现 lowcode-engine 的 NodeRendererProps 约定），按需引入 echarts 模块 */
  import { use } from 'echarts/core'
  import { CanvasRenderer } from 'echarts/renderers'
  import { BarChart, LineChart } from 'echarts/charts'
  import { GridComponent, TitleComponent, TooltipComponent } from 'echarts/components'
  import VChart from 'vue-echarts'
  import type { NodeRendererProps } from '@packages/lowcode-engine'

  use([CanvasRenderer, BarChart, LineChart, GridComponent, TitleComponent, TooltipComponent])

  defineOptions({ name: 'EchartsChart' })
  const props = defineProps<NodeRendererProps>()

  const option = computed(() => {
    const p = props.node.props as Record<string, string>
    return {
      title: { text: p.title, textStyle: { fontSize: 13 } },
      tooltip: { trigger: 'axis' },
      grid: { left: 40, right: 16, top: 36, bottom: 28 },
      xAxis: { type: 'category', data: props.rows.map((r) => r[p.xField ?? 'x']) },
      yAxis: { type: 'value' },
      series: [
        {
          type: p.chartType === 'line' ? 'line' : 'bar',
          data: props.rows.map((r) => r[p.yField ?? 'y']),
          itemStyle: { color: p.color },
        },
      ],
    }
  })
</script>

<style scoped>
  .chart {
    width: 100%;
    height: 100%;
  }
</style>
