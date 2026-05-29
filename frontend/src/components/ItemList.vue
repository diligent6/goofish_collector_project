<template>
  <div class="panel">
    <div class="panel-head">
      <span class="panel-title">商品列表</span>
      <div class="head-right">
        <select v-model="localSort" class="sel">
          <option value="want_delta">想要增量</option>
          <option value="view_delta">浏览增量</option>
          <option value="want_count">想要总数</option>
          <option value="view_count">浏览总数</option>
          <option value="inquiry_rate">询单率</option>
        </select>
        <span class="count-badge">{{ sortedItems.length }} 件</span>
      </div>
    </div>
    <div class="panel-body">
      <div v-if="!sortedItems.length" class="empty">{{ selectedShop ? '暂无商品' : '请选择店铺' }}</div>
      <div
        v-for="item in sortedItems"
        :key="item.itemId"
        class="item-card"
        :class="{ active: item.itemId === localSelectedItemId }"
        @click="$emit('select-item', item.itemId)"
      >
        <div class="ic-title">{{ item.title }}</div>
        <div class="ic-time">扫描: {{ getLatestTime(item.itemId) || '-' }}</div>
        <div class="ic-metrics">
          <div class="ic-stat ic-want">
            <div class="is-header">
              <span class="is-label">想要</span>
              <span v-if="getDelta(item.itemId,'want')" class="is-delta">+{{ getDelta(item.itemId,'want') }}</span>
            </div>
            <span class="is-num">{{ item.wantCount }}</span>
          </div>
          <div class="ic-stat ic-view">
            <div class="is-header">
              <span class="is-label">浏览</span>
              <span v-if="getDelta(item.itemId,'view')" class="is-delta">+{{ getDelta(item.itemId,'view') }}</span>
            </div>
            <span class="is-num">{{ item.viewCount }}</span>
          </div>
        </div>
        <div class="ic-inquiry">询单率 {{ fmtRate(item.wantCount, item.viewCount) }}</div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, watch } from 'vue'

const props = defineProps({
  selectedShop: { type: Object, default: null },
  selectedItemId: { type: String, default: null },
  sortBy: { type: String, default: 'want_delta' }
})
const emit = defineEmits(['select-item', 'update:sortBy'])
const localSort = ref(props.sortBy)
const localSelectedItemId = ref(props.selectedItemId)
const histories = computed(() => props.selectedShop?.itemHistories || {})

watch(() => props.sortBy, (val) => {
  localSort.value = val
})

watch(() => props.selectedItemId, (val) => {
  localSelectedItemId.value = val
})

const lastRec = id => histories.value[id]?.records?.slice(-1)[0]
const items = computed(() => props.selectedShop?.items || [])

const sortedItems = computed(() => {
  const list = [...items.value]
  switch (localSort.value) {
    case 'want_delta': return list.sort((a,b) => (lastRec(b.itemId)?.wantDelta||0) - (lastRec(a.itemId)?.wantDelta||0))
    case 'view_delta': return list.sort((a,b) => (lastRec(b.itemId)?.viewDelta||0) - (lastRec(a.itemId)?.viewDelta||0))
    case 'want_count': return list.sort((a,b) => b.wantCount - a.wantCount)
    case 'view_count': return list.sort((a,b) => b.viewCount - a.viewCount)
    case 'inquiry_rate': return list.sort((a,b) => {
      const ra = a.viewCount > 0 ? a.wantCount/a.viewCount : 0
      const rb = b.viewCount > 0 ? b.wantCount/b.viewCount : 0
      return rb - ra
    })
    default: return list
  }
})

watch(localSort, v => {
  emit('update:sortBy', v)
  const currentSelectedId = localSelectedItemId.value
  const stillExists = sortedItems.value.some(item => item.itemId === currentSelectedId)
  
  if (!currentSelectedId || !stillExists) {
    const first = sortedItems.value[0]
    if (first) {
      localSelectedItemId.value = first.itemId
      emit('select-item', first.itemId)
    }
  }
})

function getDelta(id, type) {
  const r = lastRec(id)
  return r ? (type === 'want' ? r.wantDelta : r.viewDelta) : 0
}
function getLatestTime(id) { return lastRec(id)?.capturedAtDisplay || null }
function fmtRate(w, v) { return v > 0 ? ((w/v)*100).toFixed(2)+'%' : '-' }
</script>

<style scoped>
.panel {
  height: 100%; display: flex; flex-direction: column;
  background: var(--surface); border-radius: 10px;
  box-shadow: 0 1px 6px rgba(0,0,0,0.06); overflow: hidden;
}
.panel-head {
  padding: 12px 14px 10px; display: flex; justify-content: space-between;
  align-items: center; border-bottom: 1px solid var(--border); flex-shrink: 0;
}
.panel-title { font-size: 14px; font-weight: 700; color: var(--text-primary); }
.head-right { display: flex; gap: 8px; align-items: center; }
.count-badge {
  font-size: 11px; background: var(--surface); color: var(--text-secondary);
  padding: 3px 9px; border-radius: 10px; font-weight: 600;
  border: 1px solid var(--border);
}
.sel {
  font-size: 12px; padding: 4px 10px;
  border: 1px solid var(--border); border-radius: 6px;
  background: var(--surface); color: var(--text-primary); cursor: pointer;
  min-width: 120px;
}
.panel-body { flex: 1; overflow-y: auto; padding: 10px; }
.empty { padding: 30px; text-align: center; color: var(--text-muted); font-size: 12px; }

.item-card {
  padding: 12px; margin-bottom: 8px;
  background: var(--surface); border-radius: 10px;
  cursor: pointer; transition: all 0.15s;
  border: 1px solid var(--border);
}
.item-card:hover { border-color: var(--border-focus); }
.item-card.active { border-color: var(--primary); box-shadow: 0 4px 12px var(--primary-glow); }

.ic-title {
  font-size: 13px; font-weight: 600; color: var(--text-primary); margin-bottom: 4px;
  overflow: hidden; text-overflow: ellipsis;
  display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical;
  line-height: 1.4;
}
.ic-time { font-size: 11px; color: var(--text-muted); margin-bottom: 8px; }
.ic-metrics { display: flex; gap: 8px; margin-bottom: 6px; }

.ic-stat {
  flex: 1; border-radius: 6px; padding: 8px;
  display: flex; flex-direction: column;
}
.ic-want { background: var(--danger-soft); }
.ic-view { background: var(--info-soft); }
.is-header { 
  display: flex; justify-content: space-between; 
  align-items: center; margin-bottom: 2px;
}
.is-label { font-size: 11px; color: var(--text-muted); }
.is-delta { 
  font-size: 11px; font-weight: 600; 
  padding: 1px 6px; border-radius: 10px;
}
.ic-want .is-delta { background: var(--danger-soft); color: var(--danger); }
.ic-view .is-delta { background: var(--success-soft); color: var(--success); }
.is-num { font-size: 18px; font-weight: 700; }
.ic-want .is-num { color: var(--danger); }
.ic-view .is-num { color: var(--info); }
.ic-inquiry { 
  font-size: 12px; font-weight: 600; color: var(--purple); 
  background: var(--purple-soft); padding: 6px 10px; 
  border-radius: 6px; width: 100%; box-sizing: border-box;
}
</style>
