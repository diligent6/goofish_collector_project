<script setup lang="ts">
import { computed } from 'vue'
import { Goods } from '@element-plus/icons-vue'
import { useAnalysisStore } from '@/stores/analysis'
import { formatNumber, formatDateTime, deltaClass, formatDelta, statusLabel } from '@/utils/format'

const store = useAnalysisStore()

const items = computed(() => store.sortedItems)
const selectedShop = computed(() => store.selectedShop)

function selectItem(id: string) {
  store.selectItem(id)
}

function getLatestRecord(itemId: string) {
  const shop = selectedShop.value
  if (!shop) return null
  const history = shop.itemHistories?.[itemId]
  if (!history?.records?.length) return null
  return history.records[history.records.length - 1]
}

function getWantDelta(itemId: string): number {
  const record = getLatestRecord(itemId)
  if (!record) return 0
  const snap = selectedShop.value?.latestSnapshot
  // 该商品最后记录不是最新快照 → 本次未采集到，增量归零
  if (snap && record.capturedAt !== snap.capturedAt) return 0
  return record.wantDelta ?? 0
}

function getViewDelta(itemId: string): number {
  const record = getLatestRecord(itemId)
  if (!record) return 0
  const snap = selectedShop.value?.latestSnapshot
  if (snap && record.capturedAt !== snap.capturedAt) return 0
  return record.viewDelta ?? 0
}

function getCaptureTime(itemId: string): string {
  const record = getLatestRecord(itemId)
  if (!record) return '-'
  return record.capturedAtDisplay ?? formatDateTime(record.capturedAt)
}

function isLatestBatch(itemId: string): boolean {
  const record = getLatestRecord(itemId)
  if (!record) return false
  const snap = selectedShop.value?.latestSnapshot
  if (!snap) return false
  return record.capturedAt === snap.capturedAt
}
</script>

<template>
  <div class="item-list">
    <div v-if="!selectedShop" class="item-list__empty-state">
      <ElIcon :size="48" color="#d9d9d9"><Goods /></ElIcon>
      <p>请从左侧选择一个店铺</p>
    </div>

    <template v-else>
      <div class="item-list__header">
        <div class="item-list__title">
          {{ selectedShop.shopName }}
          <ElTag size="small" type="info" class="item-list__count">
            {{ selectedShop.items?.length || 0 }} 件商品
          </ElTag>
        </div>
        <div class="item-list__status">
          <span class="status-dot" :class="`status-dot--${selectedShop.lastScanStatus || 'idle'}`" />
          {{ statusLabel(selectedShop.lastScanStatus) }}
          <span class="item-list__time" v-if="selectedShop.lastScanAt">
            · {{ formatDateTime(selectedShop.lastScanAt) }}
          </span>
        </div>
      </div>

      <ElTable
        v-if="items.length > 0"
        :data="items"
        stripe
        border
        size="small"
        style="width: 100%"
        @row-click="(row: any) => selectItem(row.itemId)"
      >
        <ElTableColumn type="index" label="#" width="44" />
        <ElTableColumn prop="title" label="商品" min-width="180" show-overflow-tooltip>
          <template #default="{ row }">
            <ElLink
              v-if="row.itemUrl"
              :href="row.itemUrl"
              target="_blank"
              :underline="false"
            >
              {{ row.title || '未命名' }}
            </ElLink>
            <span v-else>{{ row.title || '未命名' }}</span>
          </template>
        </ElTableColumn>
        <ElTableColumn label="采集时间" width="130" align="center">
          <template #default="{ row }">
            <span :class="{ 'time-latest': isLatestBatch(row.itemId) }">
              {{ getCaptureTime(row.itemId) }}
            </span>
          </template>
        </ElTableColumn>
        <ElTableColumn label="想要" width="120" align="right">
          <template #default="{ row }">
            <span class="num">{{ formatNumber(row.wantCount) }}</span>
            <span v-if="row.itemId" :class="deltaClass(getWantDelta(row.itemId))" class="delta">
              {{ getWantDelta(row.itemId) > 0 ? '+' : '' }}{{ getWantDelta(row.itemId) }}
            </span>
          </template>
        </ElTableColumn>
        <ElTableColumn label="浏览" width="120" align="right">
          <template #default="{ row }">
            <span class="num">{{ formatNumber(row.viewCount) }}</span>
            <span v-if="row.itemId" :class="deltaClass(getViewDelta(row.itemId))" class="delta">
              {{ getViewDelta(row.itemId) > 0 ? '+' : '' }}{{ getViewDelta(row.itemId) }}
            </span>
          </template>
        </ElTableColumn>
      </ElTable>

      <div v-else class="item-list__empty">
        该店铺暂无商品数据，请先执行采集
      </div>
    </template>
  </div>
</template>

<style scoped>
.item-list {
  height: 100%;
  display: flex;
  flex-direction: column;

  &__empty-state {
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    height: 100%;
    color: var(--el-text-color-placeholder);
    gap: 12px;
    font-size: 14px;
  }

  &__header {
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding-bottom: 12px;
    border-bottom: 1px solid var(--el-border-color-light);
    margin-bottom: 12px;
  }

  &__title {
    font-size: 16px;
    font-weight: 600;
    display: flex;
    align-items: center;
    gap: 8px;
  }

  &__count {
    font-weight: 400;
  }

  &__status {
    font-size: 12px;
    color: var(--el-text-color-secondary);
    display: flex;
    align-items: center;
    gap: 6px;
  }

  &__time {
    color: var(--el-text-color-placeholder);
  }

  &__empty {
    text-align: center;
    padding: 40px 0;
    color: var(--el-text-color-placeholder);
    font-size: 13px;
  }
}

.time-latest {
  font-weight: 600;
  color: var(--el-color-primary);
}

.num {
  font-weight: 600;
  font-variant-numeric: tabular-nums;
}

.delta {
  font-size: 11px;
  margin-left: 4px;
  font-variant-numeric: tabular-nums;
}

:deep(.delta.up) { color: var(--el-color-success); }
:deep(.delta.down) { color: var(--el-color-danger); }
:deep(.delta.flat) { color: var(--el-text-color-secondary); }

.status-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  display: inline-block;

  &--completed { background: var(--el-color-success); }
  &--success { background: var(--el-color-success); }
  &--running { background: var(--el-color-warning); animation: pulse 1.5s infinite; }
  &--queued { background: var(--el-color-info); }
  &--failed { background: var(--el-color-danger); }
  &--idle { background: var(--el-color-info); }
  &--empty { background: var(--el-color-warning); }
}

@keyframes pulse {
  0%, 100% { opacity: 1; }
  50% { opacity: 0.4; }
}
</style>
