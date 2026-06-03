<script setup lang="ts">
import { computed } from 'vue'
import type { SnapshotView } from '@/api/types'
import { formatNumber } from '@/utils/format'

const props = defineProps<{
  visible: boolean
  snapshots: SnapshotView[]
  metricType: 'itemCount' | 'totalWant' | 'totalView'
  shopName: string
}>()

const emit = defineEmits<{ 'update:visible': [value: boolean] }>()

const config = computed(() => {
  const map: Record<string, { title: string; label: string; fmt: (s: SnapshotView) => string }> = {
    itemCount: {
      title: '商品数历史',
      label: '商品数',
      fmt: (s) => formatNumber(s.itemCount),
    },
    totalWant: {
      title: '累计想要历史',
      label: '总想要',
      fmt: (s) => formatNumber(s.totalWant),
    },
    totalView: {
      title: '累计浏览历史',
      label: '总浏览',
      fmt: (s) => formatNumber(s.totalView),
    },
  }
  return map[props.metricType]
})

const displayCapturedAt = (capturedAt: string) => {
  try {
    const d = new Date(capturedAt)
    const month = String(d.getMonth() + 1).padStart(2, '0')
    const day = String(d.getDate()).padStart(2, '0')
    const hour = String(d.getHours()).padStart(2, '0')
    const min = String(d.getMinutes()).padStart(2, '0')
    return `${month}/${day} ${hour}:${min}`
  } catch {
    return capturedAt
  }
}

const getValue = (s: SnapshotView): number => {
  if (props.metricType === 'itemCount') return s.itemCount
  if (props.metricType === 'totalWant') return s.totalWant
  return s.totalView
}

const rows = computed(() => {
  return [...props.snapshots].reverse().map((s, idx, arr) => {
    const current = getValue(s)
    const prev = idx < arr.length - 1 ? getValue(arr[idx + 1]) : null
    let delta: string
    if (prev === null) {
      delta = '—'
    } else {
      const diff = current - prev
      delta = diff > 0 ? `+${diff}` : String(diff)
    }
    return {
      capturedAt: displayCapturedAt(s.capturedAt),
      value: current,
      delta,
    }
  })
})
</script>

<template>
  <ElDialog
    :model-value="props.visible"
    :title="`${config.title} - ${props.shopName}`"
    width="420px"
    :close-on-click-modal="true"
    @update:model-value="emit('update:visible', $event)"
  >
    <div class="metric-history">
      <table class="metric-table">
        <thead>
          <tr>
            <th class="metric-table__time">采集时间</th>
            <th class="metric-table__val">{{ config.label }}</th>
            <th class="metric-table__delta">较上次变化</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="(row, idx) in rows" :key="idx">
            <td class="metric-table__time">{{ row.capturedAt }}</td>
            <td class="metric-table__val">{{ formatNumber(row.value) }}</td>
            <td class="metric-table__delta">
              <span
                v-if="row.delta !== '—' && row.delta.startsWith('+')"
                class="delta-up"
              >{{ row.delta }}</span>
              <span
                v-else-if="row.delta !== '—' && row.delta.startsWith('-')"
                class="delta-down"
              >{{ row.delta }}</span>
              <span
                v-else-if="row.delta === '+0' || row.delta === '0'"
                class="delta-zero"
              >{{ row.delta }}</span>
              <span v-else class="delta-na">{{ row.delta }}</span>
            </td>
          </tr>
        </tbody>
      </table>
      <div v-if="rows.length === 0" class="metric-empty">暂无历史数据</div>
    </div>
    <template #footer>
      <ElButton @click="emit('update:visible', false)">关闭</ElButton>
    </template>
  </ElDialog>
</template>

<style scoped>
.metric-table {
  width: 100%;
  border-collapse: collapse;
  font-size: 13px;
}
.metric-table th {
  text-align: left;
  padding: 6px 8px;
  border-bottom: 1px solid var(--el-border-color-light);
  color: var(--el-text-color-secondary);
  font-weight: 500;
}
.metric-table td {
  padding: 8px;
  border-bottom: 1px solid var(--el-border-color-lighter);
}
.metric-table__time {
  width: 40%;
}
.metric-table__val {
  width: 25%;
  font-weight: 600;
}
.metric-table__delta {
  width: 35%;
  text-align: right;
}
.delta-up {
  color: var(--el-color-success);
  font-weight: 500;
}
.delta-down {
  color: var(--el-color-danger);
  font-weight: 500;
}
.delta-zero {
  color: var(--el-text-color-placeholder);
}
.delta-na {
  color: var(--el-text-color-placeholder);
}
.metric-empty {
  text-align: center;
  padding: 24px;
  color: var(--el-text-color-placeholder);
}
</style>
