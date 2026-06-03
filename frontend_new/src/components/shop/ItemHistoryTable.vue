<script setup lang="ts">
import type { ItemHistoryRecord } from '@/api/types'
import { formatNumber } from '@/utils/format'

defineProps<{
  records: ItemHistoryRecord[]
}>()
</script>

<template>
  <ElTable v-if="records.length > 0" :data="records" stripe size="small" style="width: 100%">
    <ElTableColumn prop="capturedAtDisplay" label="时间" width="160" />
    <ElTableColumn label="想要" width="140" align="right">
      <template #default="{ row }">
        {{ formatNumber(row.wantCount) }}
        <span class="delta-arrow">→</span>
        <span :class="row.wantDelta > 0 ? 'up' : 'flat'">
          {{ row.wantDelta > 0 ? '+' : '' }}{{ row.wantDelta }}
        </span>
      </template>
    </ElTableColumn>
    <ElTableColumn label="浏览" width="140" align="right">
      <template #default="{ row }">
        {{ formatNumber(row.viewCount) }}
        <span class="delta-arrow">→</span>
        <span :class="row.viewDelta > 0 ? 'up' : 'flat'">
          {{ row.viewDelta > 0 ? '+' : '' }}{{ row.viewDelta }}
        </span>
      </template>
    </ElTableColumn>
    <ElTableColumn label="询单率" width="160" align="right">
      <template #default="{ row }">
        {{ row.inquiryRateDisplay || '-' }}
        <span class="delta-arrow">→</span>
        <span :class="row.inquiryRateDelta != null ? (row.inquiryRateDelta > 0 ? 'up' : row.inquiryRateDelta < 0 ? 'down' : 'flat') : 'flat'">
          {{ row.inquiryRateDelta != null ? (row.inquiryRateDelta > 0 ? '+' : '') + (row.inquiryRateDelta * 100).toFixed(2) + '%' : '-' }}
        </span>
      </template>
    </ElTableColumn>
  </ElTable>
  <div v-else class="empty">暂无历史数据</div>
</template>

<style scoped>
.delta-arrow { margin: 0 4px; color: var(--el-text-color-secondary); font-size: 12px; }
.up { color: var(--el-color-success); font-weight: 600; }
.down { color: var(--el-color-danger); font-weight: 600; }
.flat { color: var(--el-text-color-secondary); }
.empty { text-align: center; padding: 20px; color: var(--el-text-color-placeholder); font-size: 13px; }
</style>
