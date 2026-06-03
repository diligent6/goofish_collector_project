<script setup lang="ts">
import { computed } from 'vue'
import { useAnalysisStore } from '@/stores/analysis'
import { formatNumber } from '@/utils/format'

const store = useAnalysisStore()

const totalProducts = computed(() => store.shops.reduce((acc, s) => acc + (s.onSaleCount || 0), 0))

const stats = computed(() => [
  { label: '总店铺', value: formatNumber(store.shops.length), color: '#409eff', icon: '🏪' },
  { label: '总商品', value: formatNumber(totalProducts.value), color: '#67c23a', icon: '📦' },
  { label: '想要增量', value: formatNumber(store.totals.wantDelta), color: '#e6a23c', icon: '📈' },
  { label: '浏览增量', value: formatNumber(store.totals.viewDelta), color: '#f56c6c', icon: '👁' },
])
</script>

<template>
  <div class="shop-hero">
    <div
      v-for="s in stats"
      :key="s.label"
      class="shop-hero__card"
    >
      <div class="shop-hero__icon" :style="{ background: s.color + '15', color: s.color }">
        {{ s.icon }}
      </div>
      <div class="shop-hero__info">
        <div class="shop-hero__value">{{ s.value }}</div>
        <div class="shop-hero__label">{{ s.label }}</div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.shop-hero {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(160px, 1fr));
  gap: 16px;
  margin-bottom: 16px;

  &__card {
    display: flex;
    align-items: center;
    gap: 14px;
    background: var(--app-surface, #fff);
    border: 1px solid var(--app-border, #e4e7ed);
    border-radius: 8px;
    padding: 16px 18px;
    transition: box-shadow 0.2s;

    &:hover {
      box-shadow: 0 2px 12px rgba(0, 0, 0, 0.06);
    }
  }

  &__icon {
    width: 42px;
    height: 42px;
    border-radius: 10px;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 20px;
    flex-shrink: 0;
  }

  &__info {
    min-width: 0;
  }

  &__value {
    font-size: 22px;
    font-weight: 700;
    line-height: 1.2;
    color: var(--el-text-color-primary);
  }

  &__label {
    font-size: 12px;
    color: var(--el-text-color-secondary);
    margin-top: 2px;
  }
}
</style>
