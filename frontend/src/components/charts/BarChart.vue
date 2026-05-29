<template>
  <div class="chart-container">
    <v-chart :option="chartOption" autoresize />
  </div>
</template>

<script setup>
import { computed } from 'vue'
import VChart, { THEME_KEY } from 'vue-echarts'
import { use } from 'echarts/core'
import { CanvasRenderer } from 'echarts/renderers'
import { BarChart } from 'echarts/charts'
import { GridComponent, TooltipComponent, LegendComponent } from 'echarts/components'

use([CanvasRenderer, BarChart, GridComponent, TooltipComponent, LegendComponent])

const props = defineProps({
  title: { type: String, default: '' },
  data: { type: Array, default: () => [] },
  xKey: { type: String, default: 'name' },
  yKey: { type: String, default: 'value' },
  height: { type: String, default: '300px' },
  color: { type: String, default: '#6366f1' }
})

const chartOption = computed(() => ({
  title: {
    text: props.title,
    left: 'center',
    textStyle: {
      fontSize: 14,
      fontWeight: 500,
      color: 'var(--text)'
    }
  },
  tooltip: {
    trigger: 'axis',
    axisPointer: { type: 'shadow' }
  },
  grid: {
    left: '3%',
    right: '4%',
    bottom: '3%',
    containLabel: true
  },
  xAxis: {
    type: 'category',
    data: props.data.map(item => item[props.xKey]),
    axisLabel: {
      color: 'var(--text-muted)',
      rotate: props.data.length > 6 ? 30 : 0
    }
  },
  yAxis: {
    type: 'value',
    axisLabel: { color: 'var(--text-muted)' }
  },
  series: [{
    type: 'bar',
    data: props.data.map(item => item[props.yKey]),
    itemStyle: {
      color: props.color,
      borderRadius: [4, 4, 0, 0]
    },
    barWidth: '60%'
  }]
}))
</script>

<style scoped>
.chart-container {
  width: 100%;
  height: v-bind(height);
  min-height: 200px;
}
</style>
