<script setup lang="ts">
import { computed, ref, onMounted, onBeforeUnmount, watch, nextTick } from 'vue'
import * as echarts from 'echarts'
import type { ItemHistoryRecord } from '@/api/types'

const props = withDefaults(defineProps<{
  records: ItemHistoryRecord[]
  height?: string
}>(), {
  height: '200px',
})

const chartRef = ref<HTMLElement>()
let chart: echarts.ECharts | null = null

function renderChart() {
  if (!chartRef.value || !props.records.length) return

  if (!chart) {
    chart = echarts.init(chartRef.value)
  }

  const dates = props.records.map((r) => r.capturedAtDisplay || '')
  const wants = props.records.map((r) => r.wantCount)
  const views = props.records.map((r) => r.viewCount)

  chart.setOption({
    tooltip: { trigger: 'axis' },
    legend: { data: ['想要', '浏览'], bottom: 0, icon: 'circle', itemWidth: 8 },
    grid: { left: 50, right: 16, top: 8, bottom: 36 },
    xAxis: {
      type: 'category',
      data: dates,
      axisLabel: { fontSize: 10 },
    },
    yAxis: { type: 'value', minInterval: 1 },
    series: [
      {
        name: '想要',
        type: 'line',
        data: wants,
        smooth: true,
        lineStyle: { color: '#e6a23c', width: 2 },
        itemStyle: { color: '#e6a23c' },
        areaStyle: { color: 'rgba(230, 162, 60, 0.1)' },
      },
      {
        name: '浏览',
        type: 'line',
        data: views,
        smooth: true,
        lineStyle: { color: '#409eff', width: 2 },
        itemStyle: { color: '#409eff' },
        areaStyle: { color: 'rgba(64, 158, 255, 0.1)' },
      },
    ],
  })
}

function handleResize() {
  chart?.resize()
}

watch(() => props.records, () => {
  renderChart()
  nextTick(() => chart?.resize())
}, { deep: true })

onMounted(() => {
  // 延迟初始化，确保容器可见后再渲染
  nextTick(() => {
    renderChart()
    nextTick(() => chart?.resize())
  })
  window.addEventListener('resize', handleResize)
  // 监听容器尺寸变化（tab 切换等场景）
  const ro = new ResizeObserver(() => chart?.resize())
  if (chartRef.value) ro.observe(chartRef.value)
  // 组件卸载时断开观察器
  onBeforeUnmount(() => ro.disconnect())
})

onBeforeUnmount(() => {
  window.removeEventListener('resize', handleResize)
  chart?.dispose()
})
</script>

<template>
  <div ref="chartRef" :style="{ height, width: '100%' }" />
</template>
