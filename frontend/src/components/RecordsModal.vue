<template>
  <Teleport to="body">
  <div v-if="visible" class="rm-overlay" @click.self="$emit('close')">
    <div class="rm-modal">
      <div class="rm-head">
        <div style="display:flex;align-items:center;gap:8px">
          <span>📊</span>
          <span class="rm-title">历史记录详情</span>
        </div>
        <button class="rm-close" @click="$emit('close')">✕</button>
      </div>
      <div class="rm-body">
        <div v-if="!history?.records?.length" class="rm-empty">暂无记录</div>
        <template v-else>
          <div class="rm-item-row">
            <span class="rm-item-title">{{ history.title }}</span>
            <span class="rm-count">{{ history.records.length }} 条记录</span>
          </div>
          <table class="rm-table">
            <thead>
              <tr>
                <th>时间</th><th>想要数</th><th>浏览数</th>
                <th>新增想要</th><th>新增浏览</th><th>询单率</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="(r, i) in reversedRecords" :key="i">
                <td>{{ r.capturedAtDisplay || '-' }}</td>
                <td class="rm-want">{{ r.wantCount }}</td>
                <td class="rm-view">{{ r.viewCount }}</td>
                <td><span class="rm-badge" :class="r.wantDelta > 0 ? 'rm-green' : 'rm-gray'">{{ r.wantDelta > 0 ? '+'+r.wantDelta : r.wantDelta }}</span></td>
                <td><span class="rm-badge" :class="r.viewDelta > 0 ? 'rm-green' : 'rm-gray'">{{ r.viewDelta > 0 ? '+'+r.viewDelta : r.viewDelta }}</span></td>
                <td class="rm-inquiry">{{ r.inquiryRateDisplay || '-' }}</td>
              </tr>
            </tbody>
          </table>
        </template>
      </div>
    </div>
  </div>
  </Teleport>
</template>

<script setup>
import { computed } from 'vue'
const props = defineProps({ visible: { type: Boolean, default: false }, history: { type: Object, default: null } })
defineEmits(['close'])
const reversedRecords = computed(() => [...(props.history?.records || [])].reverse())
</script>

<style>
.rm-overlay {
  position: fixed; top: 0; left: 0; right: 0; bottom: 0;
  background: rgba(0,0,0,0.5); backdrop-filter: blur(4px);
  display: flex; align-items: center; justify-content: center;
  z-index: 9999;
}
.rm-modal {
  background: var(--surface); border-radius: 12px;
  width: 90%; max-width: 900px; max-height: 85vh;
  display: flex; flex-direction: column;
  box-shadow: 0 20px 60px rgba(0,0,0,0.3);
}
.rm-head {
  padding: 16px 20px; border-bottom: 1px solid var(--border);
  display: flex; justify-content: space-between; align-items: center; flex-shrink: 0;
}
.rm-title { font-size: 15px; font-weight: 700; color: var(--text-primary); }
.rm-close { background: none; border: none; cursor: pointer; font-size: 16px; color: var(--text-muted); padding: 4px 8px; border-radius: 4px; }
.rm-close:hover { background: var(--surface-hover); color: var(--text-primary); }
.rm-body { flex: 1; overflow-y: auto; padding: 16px 20px; }
.rm-empty { text-align: center; color: var(--text-muted); padding: 40px; }
.rm-item-row { display: flex; justify-content: space-between; align-items: flex-start; margin-bottom: 14px; gap: 12px; }
.rm-item-title { font-size: 14px; font-weight: 600; color: var(--text-primary); line-height: 1.4; }
.rm-count { flex-shrink: 0; font-size: 11px; background: var(--primary-soft); color: var(--primary); padding: 2px 8px; border-radius: 10px; font-weight: 600; }
.rm-table { width: 100%; border-collapse: collapse; font-size: 13px; }
.rm-table th { text-align: left; padding: 9px 12px; background: var(--surface); color: var(--text-muted); font-weight: 600; font-size: 12px; border-bottom: 1px solid var(--border); border-top: 1px solid var(--border); }
.rm-table td { padding: 10px 12px; border-bottom: 1px solid var(--border-light); color: var(--text-primary); }
.rm-table tr:hover td { background: var(--surface-hover); }
.rm-want { color: var(--danger); font-weight: 600; }
.rm-view { color: var(--info); font-weight: 600; }
.rm-inquiry { color: var(--purple); font-weight: 600; }
.rm-badge { display: inline-block; padding: 2px 8px; border-radius: 4px; font-size: 12px; font-weight: 600; }
.rm-green { background: var(--success-soft); color: var(--success); }
.rm-gray { background: var(--surface); color: var(--text-muted); border: 1px solid var(--border); }
</style>
