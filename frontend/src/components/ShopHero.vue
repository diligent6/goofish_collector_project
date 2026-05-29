<template>
  <div v-if="shop" class="hero">
    <div class="hero-card hero-card-info">
      <div class="hero-name-row">
        <h2 class="hero-name">{{ shop.shopName }}</h2>
        <span class="status-chip" :class="statusClass">{{ statusLabel }}</span>
        <button class="edit-btn" @click="$emit('edit-shop-name')">✎ 编辑</button>
      </div>
      <div class="hero-meta">录入: {{ shop.createdAtDisplay || '-' }} · 扫描: {{ shop.lastScanDisplay || '-' }}</div>
      <a v-if="shop.shopUrl" :href="shop.shopUrl" target="_blank" class="hero-link">打开店铺主页 ↗</a>
    </div>
    <div class="hero-card hero-card-want">
      <div class="hs-value">{{ shop.stats?.totalWant?.toLocaleString() ?? 0 }}</div>
      <div class="hs-label">店铺总想要</div>
      <div class="hs-delta hs-delta-want" :class="deltaClass(shop.stats?.wantDelta)">
        {{ formatDeltaArrow(shop.stats?.wantDelta) }}
      </div>
    </div>
    <div class="hero-card hero-card-view">
      <div class="hs-value">{{ shop.stats?.totalView?.toLocaleString() ?? 0 }}</div>
      <div class="hs-label">店铺总浏览</div>
      <div class="hs-delta hs-delta-view" :class="deltaClass(shop.stats?.viewDelta)">
        {{ formatDeltaArrow(shop.stats?.viewDelta) }}
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({ shop: { type: Object, default: null } })
defineEmits(['edit-shop-name'])

const statusMap = {
  completed: { label: '已完成', cls: 'chip-success' },
  empty: { label: '空店铺', cls: 'chip-warn' },
  page_not_ready: { label: '未加载', cls: 'chip-warn' },
  account_banned: { label: '已封禁', cls: 'chip-danger' },
  antiscrap_degraded: { label: '反爬降级', cls: 'chip-danger' },
}
const statusLabel = computed(() => statusMap[props.shop?.lastScanStatus]?.label || props.shop?.lastScanStatus || '-')
const statusClass = computed(() => statusMap[props.shop?.lastScanStatus]?.cls || 'chip-default')

function deltaClass(v) { return Number(v) > 0 ? 'delta-up' : Number(v) < 0 ? 'delta-down' : 'delta-flat' }
function formatDeltaArrow(v) {
  const n = Number(v) || 0
  return n > 0 ? `↑ +${n}` : n < 0 ? `↓ ${n}` : '+0'
}
</script>

<style scoped>
.hero {
  margin: 10px 16px 0;
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 14px;
  align-items: stretch;
  justify-content: center;
  flex-shrink: 0;
}

.hero-card {
  background: var(--surface);
  border-radius: 12px;
  padding: 16px 20px;
  box-shadow: 0 1px 6px rgba(0,0,0,0.06);
  display: flex;
  flex-direction: column;
  justify-content: center;
  align-items: center;
  text-align: center;
  position: relative;
  overflow: hidden;
  min-width: 0;
}
.hero-card::before {
  content: '';
  position: absolute;
  top: 0; left: 0; right: 0;
  height: 3px;
}
.hero-card-info::before { background: var(--primary); }
.hero-card-want::before { background: var(--danger); }
.hero-card-view::before { background: var(--info); }

.hero-card-info {
  align-items: flex-start;
  text-align: left;
}

.hero-name-row { display: flex; align-items: center; gap: 10px; margin-bottom: 6px; flex-wrap: wrap; }
.hero-name { font-size: 18px; font-weight: 700; margin: 0; color: var(--text-primary); }
.edit-btn {
  font-size: 12px; color: var(--text-secondary); background: none; border: none;
  cursor: pointer; padding: 2px 6px; border-radius: 4px;
}
.edit-btn:hover { background: var(--surface-hover); color: var(--primary); }
.hero-meta { font-size: 12px; color: var(--text-muted); margin-bottom: 6px; }
.hero-link { font-size: 12px; color: var(--primary); text-decoration: none; }
.hero-link:hover { text-decoration: underline; }

.hs-value { font-size: 32px; font-weight: 800; line-height: 1.1; }
.hero-card-want .hs-value { color: var(--danger); }
.hero-card-view .hs-value { color: var(--info); }
.hs-label { font-size: 12px; color: var(--text-muted); margin: 6px 0 4px; }
.hs-delta {
  font-size: 11px; font-weight: 600;
  padding: 2px 10px; border-radius: 10px;
  display: inline-block;
  margin-top: 2px;
}
.hs-delta-want { background: var(--danger-soft); color: var(--danger); }
.hs-delta-view { background: var(--success-soft); color: var(--success); }
.delta-flat { color: var(--text-muted); }

.status-chip {
  font-size: 11px; padding: 2px 8px; border-radius: 20px; font-weight: 600;
}
.chip-success { background: var(--success-soft); color: var(--success); }
.chip-warn { background: var(--warning-soft); color: var(--warning); }
.chip-danger { background: var(--danger-soft); color: var(--danger); }
.chip-default { background: var(--surface); color: var(--text-secondary); border: 1px solid var(--border); }
</style>
