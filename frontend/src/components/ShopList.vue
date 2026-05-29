<template>
  <div class="panel">
    <div class="panel-head">
      <span class="panel-title">店铺列表</span>
      <div class="head-right">
        <select v-model="localGroupFilter" class="sel">
          <option value="all">全部分组</option>
          <option v-for="g in groups" :key="g.id" :value="g.id">{{ g.name }}</option>
        </select>
        <button class="icon-btn" @click="$emit('open-group-manager')">☰</button>
      </div>
    </div>
    <div class="panel-search">
      <span class="shop-count">{{ filteredShops.length }} 家</span>
      <input v-model="localSearch" placeholder="搜索店铺..." class="search-inp" />
    </div>
    <div class="panel-body">
      <div v-if="!filteredShops.length" class="empty">暂无店铺</div>
      <div
        v-for="shop in filteredShops"
        :key="shop.shopKey"
        class="shop-card"
        :class="{ active: shop.shopKey === selectedShopKey }"
        @click="$emit('select-shop', shop.shopKey)"
      >
        <div class="sc-name">
          {{ shop.shopName }}
          <button class="edit-btn" @click.stop="$emit('edit-shop-name', shop)">✎</button>
        </div>
        <div class="sc-tags">
          <span class="chip" :class="statusCls(shop.lastScanStatus)">{{ statusLbl(shop.lastScanStatus) }}</span>
          <span class="chip chip-gray">{{ shop.snapshotCount }}次</span>
          <span class="chip chip-gray">{{ shop.itemCount }}件</span>
        </div>
        <div class="sc-time">扫: {{ shop.lastScanDisplay || '-' }}</div>
        <select class="sel sel-full" :value="shop.groupId" @change="$emit('assign-shop', shop.shopKey, $event.target.value)" @click.stop>
          <option v-for="g in groups" :key="g.id" :value="g.id">{{ g.name }}</option>
        </select>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, watch } from 'vue'

const props = defineProps({
  shops: { type: Array, default: () => [] },
  groups: { type: Array, default: () => [] },
  selectedShopKey: { type: String, default: null },
  groupFilter: { type: String, default: 'all' },
  searchKeyword: { type: String, default: '' }
})
const emit = defineEmits(['select-shop','assign-shop','edit-shop-name','open-group-manager','update:groupFilter','update:searchKeyword'])

const localGroupFilter = ref(props.groupFilter)
const localSearch = ref(props.searchKeyword)
watch(localGroupFilter, v => emit('update:groupFilter', v))
watch(localSearch, v => emit('update:searchKeyword', v))

const filteredShops = computed(() => {
  let r = props.shops
  if (localGroupFilter.value !== 'all') {
    const target = String(localGroupFilter.value)
    r = r.filter(s => String(s.groupId) === target)
  }
  if (localSearch.value) {
    const kw = localSearch.value.toLowerCase()
    r = r.filter(s => (s.shopName||'').toLowerCase().includes(kw))
  }
  return r
})

const statusMap = {
  completed: { label: '已完成', cls: 'chip-success' },
  empty: { label: '空店铺', cls: 'chip-warn' },
  page_not_ready: { label: '未加载', cls: 'chip-warn' },
  account_banned: { label: '已封禁', cls: 'chip-danger' },
  antiscrap_degraded: { label: '反爬', cls: 'chip-danger' },
}
function statusLbl(s) { return statusMap[s]?.label || s || '-' }
function statusCls(s) { return statusMap[s]?.cls || 'chip-gray' }
</script>

<style scoped>
.panel {
  height: 100%; display: flex; flex-direction: column;
  background: var(--surface); border-radius: 10px;
  box-shadow: 0 1px 6px rgba(0,0,0,0.06); overflow: hidden;
}
.panel-head {
  padding: 10px 12px 8px; display: flex; justify-content: space-between;
  align-items: center; border-bottom: 1px solid var(--border); flex-shrink: 0;
}
.panel-title { font-size: 13px; font-weight: 700; color: var(--text-primary); }
.head-right { display: flex; gap: 6px; align-items: center; }
.panel-search {
  padding: 7px 12px; border-bottom: 1px solid var(--border);
  display: flex; align-items: center; gap: 8px; flex-shrink: 0;
}
.shop-count {
  font-size: 11px; background: var(--primary-soft); color: var(--primary);
  padding: 2px 7px; border-radius: 10px; font-weight: 600; white-space: nowrap;
}
.search-inp {
  flex: 1; padding: 4px 8px; font-size: 12px;
  border: 1px solid var(--border); border-radius: 6px; outline: none;
  background: var(--surface); color: var(--text-primary);
}
.search-inp:focus { border-color: var(--primary); }
.panel-body { flex: 1; overflow-y: auto; }
.empty { padding: 20px; text-align: center; color: var(--text-muted); font-size: 12px; }

.shop-card {
  padding: 9px 12px; border-bottom: 1px solid var(--border-light);
  cursor: pointer; transition: background 0.12s;
}
.shop-card:hover { background: var(--surface-hover); }
.shop-card.active { background: var(--primary-soft); border-left: 3px solid var(--primary); }

.sc-name {
  font-size: 13px; font-weight: 600; color: var(--text-primary);
  display: flex; justify-content: space-between; align-items: center; margin-bottom: 5px;
}
.edit-btn {
  background: none; border: none; cursor: pointer; font-size: 11px;
  color: var(--text-muted); opacity: 0; transition: opacity 0.15s; padding: 1px 3px;
}
.shop-card:hover .edit-btn { opacity: 1; }
.sc-tags { display: flex; gap: 4px; margin-bottom: 4px; flex-wrap: wrap; }
.sc-time { font-size: 11px; color: var(--text-muted); margin-bottom: 5px; }

.chip {
  font-size: 10px; padding: 1px 6px; border-radius: 10px; font-weight: 600;
}
.chip-success { background: var(--success-soft); color: var(--success); }
.chip-warn { background: var(--warning-soft); color: var(--warning); }
.chip-danger { background: var(--danger-soft); color: var(--danger); }
.chip-gray { background: var(--surface); color: var(--text-secondary); border: 1px solid var(--border); }

.sel {
  font-size: 11px; padding: 3px 6px;
  border: 1px solid var(--border); border-radius: 5px;
  background: var(--surface); color: var(--text-primary); cursor: pointer;
}
.sel-full { width: 100%; margin-top: 2px; }
.icon-btn {
  background: none; border: 1px solid var(--border); border-radius: 5px;
  padding: 3px 7px; cursor: pointer; font-size: 12px; color: var(--text-secondary);
}
.icon-btn:hover { background: var(--surface-hover); }
</style>
