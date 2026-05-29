<template>
  <div class="chart-wrap">
    <canvas ref="canvas"></canvas>
  </div>
</template>

<script setup>
import { ref, onMounted, onUnmounted, watch, nextTick } from 'vue'
import { Chart, registerables } from 'chart.js'
Chart.register(...registerables)

const props = defineProps({
  labels: { type: Array, default: () => [] },
  values: { type: Array, default: () => [] },
  color: { type: String, required: true },
  beginAtZero: { type: Boolean, default: false },
})

const canvas = ref(null)
let chart = null

function build() {
  if (!canvas.value) return
  if (chart) { chart.destroy(); chart = null }
  if (!props.values.length) return
  chart = new Chart(canvas.value, {
    type: 'line',
    data: {
      labels: props.labels,
      datasets: [{
        data: props.values,
        borderColor: props.color,
        backgroundColor: props.color + '20',
        fill: true,
        tension: 0.3,
        pointRadius: 4,
        pointBackgroundColor: props.color,
        pointBorderColor: 'white',
        pointBorderWidth: 2,
        borderWidth: 2,
      }]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: { display: false },
        tooltip: { mode: 'index', intersect: false }
      },
      scales: {
        y: {
          beginAtZero: props.beginAtZero,
          grid: { color: 'rgba(0,0,0,0.04)' },
          ticks: { font: { size: 10 }, maxTicksLimit: 5, stepSize: 1 }
        },
        x: {
          grid: { display: false },
          ticks: { font: { size: 10 }, maxTicksLimit: 5, maxRotation: 0 }
        }
      }
    }
  })
}

watch(() => [props.labels, props.values], () => nextTick(build), { deep: true })
onMounted(() => nextTick(build))
onUnmounted(() => { if (chart) { chart.destroy(); chart = null } })
</script>

<style scoped>
.chart-wrap { width: 100%; height: 160px; }
</style>
