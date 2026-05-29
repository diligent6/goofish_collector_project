<template>
  <div class="detail-panel">
    <div v-if="!item" class="empty">
      <div style="font-size:36px">📦</div>
      <div>请选择商品查看详情</div>
    </div>
    <div v-else class="detail-scroll">
      <!-- 商品标题 -->
      <div class="d-header">
        <div class="d-title">{{ item.title }}</div>
        <a v-if="item.itemUrl" :href="item.itemUrl" target="_blank" class="d-link-btn">查看商品 ↗</a>
      </div>
      <div class="d-meta">
        所属店铺：{{ shopName }} · 共 {{ history?.records?.length || 0 }} 条记录
      </div>

      <!-- 三个统计卡片 -->
      <div class="stat-row">
        <div class="stat-card stat-want">
          <div class="sc-val">{{ history?.latestWant || 0 }}</div>
          <div class="sc-lbl">当前想要</div>
          <div class="sc-delta" :class="deltaClass(lastDelta('want'))">{{ fmtDelta(lastDelta('want')) }}</div>
        </div>
        <div class="stat-card stat-view">
          <div class="sc-val">{{ history?.latestView || 0 }}</div>
          <div class="sc-lbl">当前浏览</div>
          <div class="sc-delta" :class="deltaClass(lastDelta('view'))">{{ fmtDelta(lastDelta('view')) }}</div>
        </div>
        <div class="stat-card stat-inquiry">
          <div class="sc-val">{{ latestInquiryRate }}</div>
          <div class="sc-lbl">询单率</div>
          <div class="sc-delta" :class="inquiryDeltaClass">{{ inquiryDeltaStr }}</div>
        </div>
      </div>

      <!-- 趋势图表 -->
      <div class="chart-section">
        <div class="cs-head">
          <div class="cs-left">
            <span class="cs-label">图表模式</span>
            <button class="cs-btn" :class="{ active: chartMode === 'delta' }" @click="chartMode = 'delta'">增量</button>
            <button class="cs-btn" :class="{ active: chartMode === 'total' }" @click="chartMode = 'total'">累计</button>
          </div>
          <div class="cs-right">
            <span class="cs-label">时间范围</span>
            <button class="cs-btn" :class="{ active: chartRange === 7 }" @click="chartRange = 7">最近7次</button>
            <button class="cs-btn" :class="{ active: chartRange === 0 }" @click="chartRange = 0">全部</button>
          </div>
        </div>
        <div class="charts-row">
          <div class="chart-card">
            <div class="cc-label"><span class="dot dot-red"></span>想要数</div>
            <TrendChart :labels="chartLabels" :values="chartVals.want" color="#ef4444" :beginAtZero="chartMode === 'delta'" />
          </div>
          <div class="chart-card">
            <div class="cc-label"><span class="dot dot-cyan"></span>浏览数</div>
            <TrendChart :labels="chartLabels" :values="chartVals.view" color="#06b6d4" :beginAtZero="chartMode === 'delta'" />
          </div>
        </div>
      </div>

      <!-- 历史记录 -->
      <div class="records-section">
        <div class="rs-head">
          <span class="rs-title">历史记录</span>
          <span class="rs-count">{{ history?.records?.length || 0 }} 条</span>
          <button class="expand-btn" @click="$emit('show-records-modal')" title="展开全屏">⛶</button>
        </div>
        <div class="rec-table-wrap">
          <table class="rec-table">
            <thead>
              <tr>
                <th>时间</th><th>想要</th><th>浏览</th>
                <th>新增想要</th><th>新增浏览</th><th>询单率</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="(r, i) in reversedRecords" :key="i">
                <td>{{ r.capturedAtDisplay || '-' }}</td>
                <td class="td-want">{{ r.wantCount }}</td>
                <td class="td-view">{{ r.viewCount }}</td>
                <td><span class="delta-badge" :class="r.wantDelta > 0 ? 'db-green' : 'db-gray'">{{ r.wantDelta > 0 ? '+'+r.wantDelta : r.wantDelta }}</span></td>
                <td><span class="delta-badge" :class="r.viewDelta > 0 ? 'db-green' : 'db-gray'">{{ r.viewDelta > 0 ? '+'+r.viewDelta : r.viewDelta }}</span></td>
                <td class="td-inquiry">{{ r.inquiryRateDisplay || '-' }}</td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed } from 'vue'
import TrendChart from './TrendChart.vue'

const props = defineProps({
  item: { type: Object, default: null },
  history: { type: Object, default: null },
  shopName: { type: String, default: '' }
})
defineEmits(['show-records-modal'])

const chartMode = ref('delta')
const chartRange = ref(7)

const reversedRecords = computed(() => [...(props.history?.records || [])].reverse())

const filteredRecords = computed(() => {
  const recs = props.history?.records || []
  if (chartRange.value > 0 && recs.length > chartRange.value) {
    return recs.slice(-chartRange.value)
  }
  return recs
})

const chartVals = computed(() => {
  const recs = filteredRecords.value
  const displayRecs = chartMode.value === 'delta' && recs.length > 1 ? recs.slice(1) : recs
  return {
    want: displayRecs.map(r => chartMode.value === 'delta' ? r.wantDelta : r.wantCount),
    view: displayRecs.map(r => chartMode.value === 'delta' ? r.viewDelta : r.viewCount),
  }
})

const chartLabels = computed(() => {
  const recs = filteredRecords.value
  const displayRecs = chartMode.value === 'delta' && recs.length > 1 ? recs.slice(1) : recs
  return displayRecs.map(r => {
    const d = new Date(r.capturedAt)
    return `${d.getFullYear()}-${String(d.getMonth()+1).padStart(2,'0')}-${String(d.getDate()).padStart(2,'0')} ${String(d.getHours()).padStart(2,'0')}:${String(d.getMinutes()).padStart(2,'0')}`
  })
})

function lastDelta(type) {
  const recs = props.history?.records || []
  return recs.length ? recs[recs.length-1][type === 'want' ? 'wantDelta' : 'viewDelta'] : 0
}
function deltaClass(v) { return Number(v) > 0 ? 'delta-up' : Number(v) < 0 ? 'delta-down' : 'delta-flat' }
function fmtDelta(v) {
  const n = Number(v) || 0
  return n > 0 ? `↑ +${n}` : n < 0 ? `↓ ${n}` : '+0'
}

const latestInquiryRate = computed(() => {
  const recs = props.history?.records || []
  return recs.length ? (recs[recs.length-1].inquiryRateDisplay || '-') : '-'
})

const inquiryDeltaClass = computed(() => {
  const recs = props.history?.records || []
  if (recs.length < 2) return 'delta-flat'
  const a = recs[recs.length-1], b = recs[recs.length-2]
  if (!b.viewCount || !a.viewCount) return 'delta-flat'
  const diff = (a.wantCount/a.viewCount) - (b.wantCount/b.viewCount)
  return diff > 0 ? 'delta-up' : diff < 0 ? 'delta-down' : 'delta-flat'
})

const inquiryDeltaStr = computed(() => {
  const recs = props.history?.records || []
  if (recs.length < 2) return ''
  const a = recs[recs.length-1], b = recs[recs.length-2]
  if (!b.viewCount || !a.viewCount) return ''
  const diff = ((a.wantCount/a.viewCount) - (b.wantCount/b.viewCount)) * 100
  return diff > 0 ? `↑ +${diff.toFixed(2)}%` : diff < 0 ? `↓ ${diff.toFixed(2)}%` : `+0.00%`
})
</script>

<style scoped>
.detail-panel {
  height: 100%; background: transparent;
  display: flex; flex-direction: column; overflow: hidden;
}
.empty {
  flex: 1; display: flex; flex-direction: column;
  align-items: center; justify-content: center;
  color: var(--text-muted); font-size: 14px; gap: 10px;
  background: var(--surface); border-radius: 10px;
}
.detail-scroll { flex: 1; overflow-y: auto; display: flex; flex-direction: column; gap: 10px; }

/* 标题 */
.d-header {
  display: flex; justify-content: space-between; align-items: flex-start; gap: 12px;
  background: var(--surface); border-radius: 10px; padding: 14px 16px;
  box-shadow: 0 1px 6px rgba(0,0,0,0.06);
}
.d-title { font-size: 15px; font-weight: 600; color: var(--text-primary); line-height: 1.4; flex: 1; }
.d-link-btn {
  flex-shrink: 0; font-size: 12px; color: var(--primary);
  border: 1px solid var(--primary); padding: 4px 10px; border-radius: 6px;
  text-decoration: none; white-space: nowrap;
}
.d-link-btn:hover { background: var(--primary-soft); }
.d-meta { font-size: 12px; color: var(--text-muted); padding: 0 4px; margin-top: -4px; }

/* 统计卡片 */
.stat-row { display: grid; grid-template-columns: 1fr 1fr 1fr; gap: 12px; }
.stat-card { border-radius: 12px; padding: 18px 16px; text-align: center; border: 2px solid var(--border); }
.stat-want { background: var(--danger-soft); border-color: var(--danger); }
.stat-view { background: var(--info-soft); border-color: var(--info); }
.stat-inquiry { background: var(--purple-soft); border-color: var(--purple); }
.sc-val { font-size: 32px; font-weight: 800; line-height: 1.1; }
.stat-want .sc-val { color: var(--danger); }
.stat-view .sc-val { color: var(--info); }
.stat-inquiry .sc-val { color: var(--purple); }
.sc-lbl { font-size: 11px; color: var(--text-muted); margin: 6px 0 4px; }
.sc-delta { 
  font-size: 11px; font-weight: 600; 
  padding: 3px 10px; border-radius: 12px;
  display: inline-block;
  border: 1px solid var(--border);
}
.stat-want .sc-delta.delta-up { background: var(--danger-soft); color: var(--danger); border-color: var(--danger); }
.stat-want .sc-delta.delta-down { background: var(--danger-soft); color: var(--danger); border-color: var(--danger); }
.stat-want .sc-delta.delta-flat { background: var(--bg-secondary); color: var(--text-muted); }
.stat-view .sc-delta.delta-up { background: var(--success-soft); color: var(--success); border-color: var(--success); }
.stat-view .sc-delta.delta-down { background: var(--success-soft); color: var(--success); border-color: var(--success); }
.stat-view .sc-delta.delta-flat { background: var(--bg-secondary); color: var(--text-muted); }
.stat-inquiry .sc-delta.delta-up { background: var(--purple-soft); color: var(--purple); border-color: var(--purple); }
.stat-inquiry .sc-delta.delta-down { background: var(--bg-secondary); color: var(--text-muted); }
.stat-inquiry .sc-delta.delta-flat { background: var(--bg-secondary); color: var(--text-muted); }
.delta-flat { color: var(--text-muted); }

/* 图表区 */
.chart-section {
  background: var(--surface); border-radius: 10px; padding: 14px 16px;
  box-shadow: 0 1px 6px rgba(0,0,0,0.06);
}
.cs-head { 
  display: flex; justify-content: space-between; align-items: center; 
  margin-bottom: 12px; 
  padding: 8px 12px;
  background: var(--surface);
  border-radius: 8px;
  border: 1px solid var(--border);
}
.cs-left, .cs-right {
  display: flex; align-items: center; gap: 8px;
}
.cs-label {
  font-size: 12px; color: var(--text-secondary); font-weight: 500;
}
.cs-btn {
  padding: 4px 12px; font-size: 12px; font-weight: 600;
  border: 1px solid var(--border); border-radius: 6px;
  background: var(--surface); color: var(--text-secondary); cursor: pointer; 
  transition: all 0.15s;
}
.cs-btn:hover { border-color: var(--border-focus); }
.cs-btn.active { 
  background: var(--primary); color: white; border-color: var(--primary); 
  box-shadow: var(--primary-glow);
}
.charts-row { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; }
.chart-card { background: var(--surface); border-radius: 8px; padding: 10px 12px; border: 1px solid var(--border); }
.cc-label { font-size: 12px; font-weight: 600; color: var(--text-secondary); margin-bottom: 6px; display: flex; align-items: center; gap: 5px; }
.dot { width: 8px; height: 8px; border-radius: 50%; display: inline-block; }
.dot-red { background: var(--danger); }
.dot-cyan { background: var(--info); }

/* 历史记录 */
.records-section {
  background: var(--surface); border-radius: 10px; padding: 14px 16px;
  box-shadow: 0 1px 6px rgba(0,0,0,0.06);
}
.rs-head { display: flex; align-items: center; gap: 8px; margin-bottom: 10px; }
.rs-title { font-size: 13px; font-weight: 700; color: var(--text-primary); }
.rs-count {
  font-size: 11px; background: var(--surface); color: var(--text-secondary);
  padding: 1px 7px; border-radius: 10px; font-weight: 600;
  border: 1px solid var(--border);
}
.expand-btn {
  margin-left: auto; background: none; border: 1px solid var(--border);
  border-radius: 5px; padding: 2px 7px; cursor: pointer; font-size: 13px; color: var(--text-secondary);
}
.expand-btn:hover { background: var(--surface-hover); }
.rec-table-wrap { max-height: 220px; overflow-y: auto; }
.rec-table { width: 100%; border-collapse: collapse; font-size: 12px; }
.rec-table th {
  text-align: left; padding: 7px 10px;
  background: var(--surface); color: var(--text-muted); font-weight: 600;
  border-bottom: 1px solid var(--border); position: sticky; top: 0;
  border-top: 1px solid var(--border);
}
.rec-table td { padding: 8px 10px; border-bottom: 1px solid var(--border-light); color: var(--text-primary); }
.rec-table tr:hover td { background: var(--surface-hover); }
.td-want { color: var(--danger); font-weight: 600; }
.td-view { color: var(--info); font-weight: 600; }
.td-inquiry { color: var(--purple); font-weight: 600; }
.delta-badge {
  display: inline-block; padding: 1px 7px; border-radius: 4px;
  font-size: 11px; font-weight: 600;
}
.db-green { background: var(--success-soft); color: var(--success); }
.db-gray { background: var(--surface); color: var(--text-muted); border: 1px solid var(--border); }
</style>
