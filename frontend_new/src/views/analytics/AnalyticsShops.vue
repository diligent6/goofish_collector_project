<script setup lang="ts">
import { computed, onMounted, reactive, ref, watch } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { ElInputNumber } from 'element-plus'
import {
  Check,
  Clock,
  CopyDocument,
  Delete,
  Download,
  Edit,
  Goods,
  Link,
  Plus,
  Refresh,
  Search,
  Setting,
  Shop,
  TrendCharts,
  Upload,
  VideoPlay,
  View,
} from '@element-plus/icons-vue'
import { deleteShopItem } from '@/api/shops'
import { useAnalysisStore } from '@/stores/analysis'
import { useCollectStore } from '@/stores/collect'
import { fallbackItemUrl, useItemCartStore } from '@/stores/itemCart'
import { formatDateTime, formatNumber, statusLabel } from '@/utils/format'
import { copyToClipboard } from '@/utils/clipboard'
import * as echarts from 'echarts'
import type { FormInstance } from 'element-plus'
import type { ItemView, ShopView } from '@/api/types'
import RecordsModal from '@/components/shop/RecordsModal.vue'
import MetricHistoryModal from '@/components/shop/MetricHistoryModal.vue'
import LinkManager from '@/components/common/LinkManager.vue'
import GroupManager from '@/components/shop/ShopGroupManager.vue'
import ItemCartFloat from '@/components/shop/ItemCartFloat.vue'

const analysisStore = useAnalysisStore()
const collectStore = useCollectStore()
const cart = useItemCartStore()

const showRecords = ref(false)
const showItemHistory = ref(false)
const showLinkManager = ref(false)
const showGroupManager = ref(false)
const showMetricHistory = ref(false)
const columnVisibility = ref<Record<string, boolean>>(Object.assign({
  saleCount: true,
  collectedCount: true,
  scanLimit: true,
  totalWant: true,
  totalView: true,
  lastScan: true,
}, JSON.parse(localStorage.getItem('shopColumnVisibility') || '{}')))
function toggleColumn(key: string) {
  columnVisibility.value[key] = !columnVisibility.value[key]
  localStorage.setItem('shopColumnVisibility', JSON.stringify(columnVisibility.value))
}

const metricHistoryShop = ref<ShopView | null>(null)
const metricHistoryType = ref<'itemCount' | 'totalWant' | 'totalView'>('itemCount')
const showShopDetail = ref(false)
const showRename = ref(false)
const renameForm = reactive({ shopKey: '', name: '' })

const showSettings = ref(false)
const showBatchAdd = ref(false)
const batchAddText = ref('')
const settingsDefaultLimit = ref(100)
const editingShopLimit = ref<string | null>(null)
const editingLimitValue = ref<number | null>(null)


const chartMode = ref<'increment' | 'cumulative'>('increment')
const timeRange = ref<'7' | 'all'>('7')

// 复选框选择
const selectedShopKeys = ref<Set<string>>(new Set())

function toggleSelectShop(shopKey: string) {
  const next = new Set(selectedShopKeys.value)
  if (next.has(shopKey)) {
    next.delete(shopKey)
  } else {
    next.add(shopKey)
  }
  selectedShopKeys.value = next
}

function toggleSelectAll() {
  if (selectedShopKeys.value.size === analysisStore.shops.length) {
    selectedShopKeys.value = new Set()
  } else {
    selectedShopKeys.value = new Set(analysisStore.shops.map(s => s.shopKey))
  }
}

function wantDeltaStyle(delta: number) {
  return { color: delta > 0 ? '#ef4444' : '#9ca3af' }
}

function viewDeltaStyle(delta: number) {
  return { color: delta > 0 ? '#10b981' : '#9ca3af' }
}

const isAllSelected = computed(() =>
  analysisStore.shops.length > 0 && selectedShopKeys.value.size === analysisStore.shops.length
)

// 实时采集任务状态映射（shopKey → task status）
const runningShopStatus = computed(() => {
  const map = new Map<string, string>()
  for (const [, task] of Object.entries(collectStore.runningTasks)) {
    if (task.kind !== 'shop') continue
    const link = collectStore.shopLinks.find(l => l.id === task.linkId)
    if (!link) continue
    const linkUserId = extractUserId(link.url)
    if (!linkUserId) continue
    for (const shop of analysisStore.shops) {
      const shopUrl = shop.shopUrl || `https://www.goofish.com/personal?userId=${shop.shopKey}`
      if (extractUserId(shopUrl) === linkUserId) {
        map.set(shop.shopKey, task.status)
      }
    }
  }
  return map
})

function getShopTaskStatus(shopKey: string): string | undefined {
  return runningShopStatus.value.get(shopKey)
}

function getShopStatusKind(shop: ShopView): string {
  const taskStatus = getShopTaskStatus(shop.shopKey)
  if (taskStatus === 'running') return 'running'
  if (taskStatus === 'queued') return 'queued'
  return shopStatusKind(shop.lastScanStatus || 'idle')
}

function getShopStatusLabel(shop: ShopView): string {
  const taskStatus = getShopTaskStatus(shop.shopKey)
  if (taskStatus === 'running') return '采集中…'
  if (taskStatus === 'queued') return '排队中'
  return statusLabel(shop.lastScanStatus)
}

onMounted(async () => {
  await analysisStore.load()
  await analysisStore.loadConfig()
  await collectStore.loadShops()
})

async function handleMetricClick(shop: ShopView, type: 'itemCount' | 'totalWant' | 'totalView') {
  metricHistoryShop.value = shop
  metricHistoryType.value = type
  showMetricHistory.value = true
}

async function handleRefresh() {
  await analysisStore.load(true)
  await analysisStore.loadConfig()
  ElMessage.success('已刷新')
}



function openShopDetail(shop: ShopView) {
  analysisStore.selectShop(shop.shopKey)
  showShopDetail.value = true
}

function openRename(shop: ShopView) {
  renameForm.shopKey = shop.shopKey
  renameForm.name = shop.shopName
  showRename.value = true
}

async function submitRename() {
  if (!renameForm.name.trim()) return
  await analysisStore.rename(renameForm.shopKey, renameForm.name.trim())
  showRename.value = false
}

async function openSettings() {
  settingsDefaultLimit.value = analysisStore.config.defaultScanLimit
  showSettings.value = true
}

async function saveSettings() {
  await analysisStore.updateConfig(settingsDefaultLimit.value)
  showSettings.value = false
}

function startEditLimit(shopKey: string, currentLimit: number | null) {
  editingShopLimit.value = shopKey
  editingLimitValue.value = currentLimit
}

async function saveShopLimit(shopKey: string) {
  if (editingShopLimit.value === shopKey) {
    await analysisStore.updateShopScanLimit(shopKey, editingLimitValue.value)
    editingShopLimit.value = null
    editingLimitValue.value = null
  }
}

function cancelEditLimit() {
  editingShopLimit.value = null
  editingLimitValue.value = null
}

async function resetShopLimit(shopKey: string) {
  await analysisStore.updateShopScanLimit(shopKey, null)
}

async function handleDeleteShopItem(item: ItemView) {
  try {
    await ElMessageBox.confirm(
      `确定删除商品「${item.title}」？该操作不可撤销，该商品的所有历史数据将一并删除。`,
      '删除商品',
      { type: 'warning', confirmButtonText: '确定删除', cancelButtonText: '取消' },
    )
    await deleteShopItem(item.itemId)
    ElMessage.success('已删除')
    await analysisStore.load(true)
  } catch { /* 取消 */ }
}

async function handleRecordsDeleted() {
  await analysisStore.load(true)
}

async function handleDeleteShop(shop: ShopView) {
  try {
    await ElMessageBox.confirm(
      `确定删除店铺「${shop.shopName}」？该操作不可撤销。`,
      '删除店铺',
      { type: 'warning', confirmButtonText: '删除', cancelButtonText: '取消' },
    )
    await analysisStore.removeShop(shop.shopKey)
  } catch {
    /* 取消 */
  }
}

function extractUserId(url: string): string | null {
  try {
    const urlObj = new URL(url)
    return urlObj.searchParams.get('userId')
  } catch {
    return null
  }
}

async function handleCollectShop(shop: ShopView) {
  const url = shop.shopUrl || `https://www.goofish.com/personal?userId=${shop.shopKey}`
  try {
    const { runBatchShopCollect, getCollectTask } = await import('@/api/collect')
    const result = await runBatchShopCollect([url])
    if (result.collected > 0) {
      ElMessage.success(`采集已启动: ${shop.shopName}`)
      // 轮询任务，完成后自动切到"本次采集"
      const taskId = result.task_ids?.[0]
      if (taskId) pollCollectUntilDone(taskId)
    } else {
      ElMessage.info(`店铺已在采集队列中: ${shop.shopName}`)
    }
  } catch (e: any) {
    ElMessage.error(`采集启动失败: ${e.message || '未知错误'}`)
  }
}

/** 轮询采集任务，成功后自动切换到"本次采集"筛选 */
async function pollCollectUntilDone(taskId: string) {
  const { getCollectTask } = await import('@/api/collect')
  const poll = async () => {
    try {
      const task = await getCollectTask(taskId)
      if (task.status === 'success') {
        analysisStore.collectStatusFilter = 'current'
        await analysisStore.load(true)
        return
      }
      if (task.status === 'failed') return
      setTimeout(poll, 1500)
    } catch {
      setTimeout(poll, 1500)
    }
  }
  setTimeout(poll, 1500)
}

/** 复制店铺链接 */
async function handleCopyShopLink(shop: ShopView) {
  const url = shop.shopUrl || `https://www.goofish.com/personal?userId=${shop.shopKey}`
  const ok = await copyToClipboard(url)
  if (ok) ElMessage.success('已复制链接')
  else ElMessage.error('复制失败')
}

/** 批量添加店铺 */
async function handleBatchAddShops() {
  const urls = batchAddText.value
    .split('\n')
    .map(s => s.trim())
    .filter(Boolean)
  if (!urls.length) return
  let ok = 0
  let fail = 0
  for (const url of urls) {
    try {
      await collectStore.addShop({ url })
      ok++
    } catch {
      fail++
    }
  }
  showBatchAdd.value = false
  batchAddText.value = ''
  if (fail === 0) ElMessage.success(`已添加 ${ok} 个链接`)
  else ElMessage.warning(`成功 ${ok} 个，失败 ${fail} 个`)
  await analysisStore.load(true)
}

/** 批量采集选中的店铺 */
async function handleBatchCollectShops() {
  if (selectedShopKeys.value.size === 0) return
  const urls = Array.from(selectedShopKeys.value)
  try {
    const { runBatchShopCollect, getCollectTask } = await import('@/api/collect')
    const result = await runBatchShopCollect(urls)
    ElMessage.success(`批量采集已启动: 成功 ${result.collected}，失败 ${result.failed}`)
    selectedShopKeys.value = new Set()
    // 轮询任务，完成后自动切到"本次采集"
    const taskId = result.task_ids?.[0]
    if (taskId) pollCollectUntilDone(taskId)
  } catch (error: any) {
    ElMessage.error(error.message || '批量采集启动失败')
  }
}

async function handleBatchDeleteShops() {
  if (selectedShopKeys.value.size === 0) return
  const count = selectedShopKeys.value.size
  try {
    await ElMessageBox.confirm(
      `确定删除选中的 ${count} 个店铺？该操作不可撤销。`,
      '批量删除店铺',
      { type: 'warning', confirmButtonText: '删除', cancelButtonText: '取消' },
    )
    await analysisStore.batchRemoveShops(Array.from(selectedShopKeys.value))
    selectedShopKeys.value = new Set()
  } catch {
    /* 取消 */
  }
}

function clearSelectedShops() {
  selectedShopKeys.value = new Set()
}

/** 管理链接 → 单条采集：成功后关弹窗，失败保留 */
function handleLinkManagerCollect(linkId: string) {
  collectStore.runShop(linkId).then(() => {
    const unwatch = watch(
      () => collectStore.shopLinks.map(l => l.id),
      (ids) => {
        if (!ids.includes(linkId)) {
          // 链接已被后端删除 → 采集成功
          showLinkManager.value = false
          ElMessage.success('采集成功，已添加到店铺列表')
          unwatch()
        }
      },
      { deep: true },
    )
    // 同时也 watch runningTasks 兜底（任务完成但链接还在 = 失败）
    const unwatchTask = watch(
      () => ({ ...collectStore.runningTasks }),
      (newTasks) => {
        if (!(linkId in newTasks)) {
          // 任务已完成，检查链接是否还在
          setTimeout(() => {
            const stillThere = collectStore.shopLinks.some(l => l.id === linkId)
            if (stillThere) {
              ElMessage.error('采集失败，请重试')
            } else {
              showLinkManager.value = false
              ElMessage.success('采集成功，已添加到店铺列表')
            }
          }, 500)
          unwatch()
          unwatchTask()
        }
      },
      { deep: true, immediate: true },
    )
  })
}

/** 管理链接 → 批量采集：全部成功才关弹窗，部分失败保留 */
async function handleLinkManagerBatchCollect(ids: string[]) {
  const { getCollectTask } = await import('@/api/collect')
  const totalCount = ids.length

  try {
    await collectStore.runBatchShops(ids, true)
    // runBatchShops 内部已轮询 + 刷新 shopLinks
    const remaining = collectStore.shopLinks.filter(l => ids.includes(l.id))
    const successCount = totalCount - remaining.length
    const failCount = remaining.length

    if (failCount === 0) {
      showLinkManager.value = false
      ElMessage.success(`全部采集成功（${successCount} 个店铺已添加到列表）`)
    } else {
      ElMessage.warning(`${successCount} 个成功，${failCount} 个失败，请重试`)
      // 弹窗不关，保留失败链接供重试
    }
  } catch {
    ElMessage.error('批量采集失败')
  }
}

const totalShops = computed(() => analysisStore.shops.length)
const activeShops = computed(
  () => analysisStore.shops.filter((s) => s.lastScanStatus === 'completed').length,
)
const totalItems = computed(() =>
  analysisStore.shops.reduce((acc, s) => acc + (s.onSaleCount || 0), 0),
)
const todayCollect = computed(() => {
  const today = new Date().toISOString().slice(0, 10)
  return analysisStore.shops.filter((s) => (s.lastScanAt || '').startsWith(today)).length
})

const currentShop = computed(() => analysisStore.selectedShop)
const currentShopItems = computed(() => analysisStore.sortedItems)
const timeFilter = ref<'all' | 'latest' | 'previous' | '7d' | '30d'>('latest')

// 商品多选（Ctrl+点击）
const selectedItemIds = ref<Set<string>>(new Set())
function toggleSelectItem(itemId: string) {
  const next = new Set(selectedItemIds.value)
  if (next.has(itemId)) {
    next.delete(itemId)
  } else {
    next.add(itemId)
  }
  selectedItemIds.value = next
}
function clearSelectedItems() {
  selectedItemIds.value = new Set()
}
async function handleBatchDeleteItems() {
  if (selectedItemIds.value.size === 0) return
  const count = selectedItemIds.value.size
  try {
    await ElMessageBox.confirm(
      `确定删除选中的 ${count} 件商品？该操作不可撤销，所有历史数据将一并删除。`,
      '批量删除商品',
      { type: 'warning', confirmButtonText: '删除', cancelButtonText: '取消' },
    )
    for (const itemId of selectedItemIds.value) {
      await deleteShopItem(itemId)
    }
    ElMessage.success(`已删除 ${count} 件商品`)
    selectedItemIds.value = new Set()
    await analysisStore.load(true)
  } catch { /* 取消 */ }
}

// 选"本次采集"时主动刷新分析数据，确保拿到最新的 isInLatestSnapshot
watch(timeFilter, async (val) => {
  if (val === 'latest') {
    await analysisStore.load(true)
  }
})

const filteredShopItems = computed(() => {
  let items = currentShopItems.value
  const lastScan = currentShop.value?.lastScanAt
  if (!lastScan) return items
  if (timeFilter.value === 'latest') {
    items = items.filter(item => {
      const history = currentShop.value?.itemHistories?.[item.itemId]
      return history?.records?.some(r => r.capturedAt === lastScan)
    })
  } else if (timeFilter.value === 'previous') {
    items = items.filter(item => !item.isInLatestSnapshot)
  } else if (timeFilter.value === '7d') {
    const cutoff = new Date()
    cutoff.setDate(cutoff.getDate() - 7)
    items = items.filter(item => {
      const history = currentShop.value?.itemHistories?.[item.itemId]
      const last = history?.records?.at(-1)
      return last && new Date(last.capturedAt) >= cutoff
    })
  } else if (timeFilter.value === '30d') {
    const cutoff = new Date()
    cutoff.setDate(cutoff.getDate() - 30)
    items = items.filter(item => {
      const history = currentShop.value?.itemHistories?.[item.itemId]
      const last = history?.records?.at(-1)
      return last && new Date(last.capturedAt) >= cutoff
    })
  }
  return items
})

const currentItem = computed(() => analysisStore.selectedItem)
const currentHistory = computed(() => analysisStore.selectedHistory)

function handleSelectItem(itemId: string, event?: MouseEvent) {
  if (event && (event.ctrlKey || event.metaKey)) {
    toggleSelectItem(itemId)
  } else {
    analysisStore.selectItem(itemId)
  }
}

function handleToggleCart(item: ItemView, e: Event) {
  e.stopPropagation()
  const shop = currentShop.value
  if (!shop) return
  const delta = getItemDelta(item.itemId)
  cart.toggle({
    itemId: item.itemId,
    itemUrl: item.itemUrl,
    title: item.title,
    shopKey: shop.shopKey,
    shopName: shop.shopName,
    wantCount: item.wantCount,
    viewCount: item.viewCount,
    wantDelta: delta.wantDelta,
    viewDelta: delta.viewDelta,
  })
}

async function copyCurrentItemLink() {
  const item = currentItem.value
  if (!item) return
  const ok = await copyToClipboard(fallbackItemUrl(item))
  if (ok) ElMessage.success('已复制')
  else ElMessage.error('复制失败')
}

function openCurrentItemLink() {
  const item = currentItem.value
  if (!item) return
  window.open(fallbackItemUrl(item), '_blank', 'noopener,noreferrer')
}

function getInquiryRate(want: number, view: number): string {
  if (!view) return '0%'
  return ((want / view) * 100).toFixed(2) + '%'
}

function getItemDelta(itemId: string) {
  const history = currentShop.value?.itemHistories?.[itemId]
  if (!history?.records || history.records.length === 0) {
    return { wantDelta: 0, viewDelta: 0 }
  }
  const latest = history.records[history.records.length - 1]
  return {
    wantDelta: latest.wantDelta || 0,
    viewDelta: latest.viewDelta || 0,
  }
}

function getItemCaptureTime(itemId: string): string {
  const history = currentShop.value?.itemHistories?.[itemId]
  if (!history?.records?.length) return '-'
  const latest = history.records[history.records.length - 1]
  return latest.capturedAtDisplay ?? formatDateTime(latest.capturedAt)
}

const filteredRecords = computed(() => {
  if (!currentHistory.value?.records) return []
  const records = currentHistory.value.records
  return timeRange.value === '7' ? records.slice(-7) : records
})

const wantTrendData = computed(() =>
  chartMode.value === 'increment'
    ? filteredRecords.value.map((r) => r.wantDelta || 0)
    : filteredRecords.value.map((r) => r.wantCount),
)

const viewTrendData = computed(() =>
  chartMode.value === 'increment'
    ? filteredRecords.value.map((r) => r.viewDelta || 0)
    : filteredRecords.value.map((r) => r.viewCount),
)

const chartLabels = computed(() => filteredRecords.value.map((r) => r.capturedAtDisplay))

// ECharts 实例
const wantChartRef = ref<HTMLDivElement | null>(null)
const viewChartRef = ref<HTMLDivElement | null>(null)
let wantChart: echarts.ECharts | null = null
let viewChart: echarts.ECharts | null = null

function initChart(container: HTMLDivElement | null, instance: echarts.ECharts | null): echarts.ECharts | null {
  if (!container) return null
  if (instance) {
    instance.resize()
    return instance
  }
  return echarts.init(container)
}

function buildChartOption(data: number[], labels: string[], color: string, name: string) {
  const minVal = chartMode.value === 'increment' ? 0 : Math.min(...data)
  const maxVal = Math.max(...data, minVal + 1)
  return {
    tooltip: {
      trigger: 'axis',
      backgroundColor: 'rgba(255,255,255,0.95)',
      borderColor: '#e5e7eb',
      borderWidth: 1,
      textStyle: { fontSize: 12, color: '#1f2937' },
      axisPointer: { type: 'cross', label: { backgroundColor: '#6b7280' } },
      formatter: (params: any) => {
        const p = params[0]
        if (!p) return ''
        return '<div style="font-weight:600;margin-bottom:4px">' + p.axisValue + '</div>'
          + '<div>' + name + ': <strong>' + p.value + '</strong></div>'
      },
    },
    grid: { left: 50, right: 20, top: 30, bottom: 30 },
    xAxis: {
      type: 'category',
      data: labels,
      axisLine: { lineStyle: { color: '#e5e7eb' } },
      axisLabel: { fontSize: 11, color: '#6b7280' },
      axisTick: { alignWithLabel: true },
    },
    yAxis: {
      type: 'value',
      min: minVal,
      max: maxVal,
      minInterval: 1,
      splitLine: { lineStyle: { color: '#e5e7eb', type: 'dashed' } },
      axisLabel: { fontSize: 11, color: '#6b7280' },
    },
    series: [{
      type: 'line',
      data: data,
      smooth: true,
      symbol: 'circle',
      symbolSize: 6,
      lineStyle: { width: 2.5, color },
      itemStyle: { color },
      areaStyle: {
        color: {
          type: 'linear', x: 0, y: 0, x2: 0, y2: 1,
          colorStops: [
            { offset: 0, color: color + '4d' },
            { offset: 1, color: color + '0d' },
          ],
        },
      },
    }],
  }
}

function updateCharts() {
  if (wantChartRef.value) {
    wantChart = initChart(wantChartRef.value, wantChart)
    wantChart?.setOption(buildChartOption(wantTrendData.value, chartLabels.value, '#ef4444', '想要数'))
  }
  if (viewChartRef.value) {
    viewChart = initChart(viewChartRef.value, viewChart)
    viewChart?.setOption(buildChartOption(viewTrendData.value, chartLabels.value, '#06b6d4', '浏览数'))
  }
}

// 数据变化时更新图表
watch([wantTrendData, viewTrendData, chartLabels], () => {
  updateCharts()
}, { deep: true })

onMounted(() => {
  updateCharts()
})

function shopStatusKind(s: string): 'success' | 'warn' | 'danger' | 'default' {
  if (s === 'completed') return 'success'
  if (s === 'empty' || s === 'page_not_ready') return 'warn'
  if (s === 'account_banned' || s === 'antiscrap_degraded') return 'danger'
  return 'default'
}
</script>

<template>
  <div class="shops-page">
    <!-- 顶部深蓝色页头 -->
    <div class="page-hero">
      <div class="page-hero__inner">
        <div class="page-hero__brand">
          <div class="page-hero__logo">
            <ElIcon :size="22"><Shop /></ElIcon>
          </div>
          <div>
            <h1 class="page-hero__title">店铺管理</h1>
            <p class="page-hero__subtitle">管理您的闲鱼店铺采集任务，实时查看商品想要 / 浏览数据</p>
          </div>
        </div>
        <div class="page-hero__actions">
          <button class="hero-btn hero-btn--ghost" @click="showRecords = true">
            <ElIcon><Clock /></ElIcon><span>历史记录</span>
          </button>
          <button class="hero-btn hero-btn--ghost" @click="showLinkManager = true">
            <ElIcon><Link /></ElIcon><span>采集链接</span>
          </button>
          <button class="hero-btn hero-btn--ghost" @click="handleRefresh">
            <ElIcon><Refresh /></ElIcon><span>刷新</span>
          </button>
          <button class="hero-btn hero-btn--ghost" @click="openSettings">
            <ElIcon><Setting /></ElIcon><span>采集设置</span>
          </button>

        </div>
      </div>
    </div>

    <!-- 店铺概览 -->
    <section class="section">
      <div class="section__head">
        <h2 class="section__title">店铺概览</h2>
        <span class="section__update">数据更新: {{ formatDateTime(new Date().toISOString()) }}</span>
      </div>
      <div class="stats-grid">
        <div class="stat-card stat-card--blue">
          <div class="stat-card__icon">
            <ElIcon :size="22"><Shop /></ElIcon>
          </div>
          <div class="stat-card__body">
            <div class="stat-card__value">{{ formatNumber(totalShops) }}</div>
            <div class="stat-card__label">总店铺数</div>
          </div>
        </div>
        <div class="stat-card stat-card--green">
          <div class="stat-card__icon">
            <ElIcon :size="22"><TrendCharts /></ElIcon>
          </div>
          <div class="stat-card__body">
            <div class="stat-card__value">{{ formatNumber(activeShops) }}</div>
            <div class="stat-card__label">活跃店铺</div>
          </div>
        </div>
        <div class="stat-card stat-card--orange">
          <div class="stat-card__icon">
            <ElIcon :size="22"><Goods /></ElIcon>
          </div>
          <div class="stat-card__body">
            <div class="stat-card__value">
              {{ formatNumber(totalItems) }}
              <span class="stat-card__delta" v-if="analysisStore.totals.onSaleDelta > 0">
                +{{ formatNumber(analysisStore.totals.onSaleDelta) }}
              </span>
              <span class="stat-card__delta stat-card__delta--neg" v-else-if="analysisStore.totals.onSaleDelta < 0">
                {{ formatNumber(analysisStore.totals.onSaleDelta) }}
              </span>
              <span class="stat-card__delta stat-card__delta--zero" v-else>
                +0
              </span>
            </div>
            <div class="stat-card__label">总商品数</div>
          </div>
        </div>
        <div class="stat-card stat-card--purple">
          <div class="stat-card__icon">
            <ElIcon :size="22"><Refresh /></ElIcon>
          </div>
          <div class="stat-card__body">
            <div class="stat-card__value">{{ formatNumber(todayCollect) }}</div>
            <div class="stat-card__label">今日采集</div>
          </div>
        </div>
      </div>
    </section>

    <!-- 店铺列表 -->
    <section class="section">
      <div class="section__head">
        <h2 class="section__title">店铺列表</h2>
        <div class="section__tools">
                    <ElDropdown trigger="click" @command="toggleColumn">
          <button class="tool-btn"><ElIcon><Setting /></ElIcon><span>列设置</span></button>
          <template #dropdown>
            <ElDropdownMenu>
              <ElDropdownItem command="saleCount"><ElCheckbox :model-value="columnVisibility.saleCount" size="small" /> 商品数</ElDropdownItem>
              <ElDropdownItem command="collectedCount"><ElCheckbox :model-value="columnVisibility.collectedCount" size="small" /> 采集数</ElDropdownItem>
              <ElDropdownItem command="scanLimit"><ElCheckbox :model-value="columnVisibility.scanLimit" size="small" /> 采集上限</ElDropdownItem>
              <ElDropdownItem command="totalWant"><ElCheckbox :model-value="columnVisibility.totalWant" size="small" /> 累计想要</ElDropdownItem>
              <ElDropdownItem command="totalView"><ElCheckbox :model-value="columnVisibility.totalView" size="small" /> 累计浏览</ElDropdownItem>
              <ElDropdownItem command="lastScan"><ElCheckbox :model-value="columnVisibility.lastScan" size="small" /> 最后采集</ElDropdownItem>
            </ElDropdownMenu>
          </template>
        </ElDropdown>
          <button class="tool-btn" @click="showGroupManager = true">
            <ElIcon><Edit /></ElIcon><span>分组管理</span>
          </button>

          <button class="tool-btn"><ElIcon><Download /></ElIcon><span>导出</span></button>
          <button class="tool-btn"><ElIcon><Upload /></ElIcon><span>导入</span></button>
        </div>
      </div>

      <div class="filter-bar">
        <ElInput
          v-model="analysisStore.keyword"
          :prefix-icon="Search"
          placeholder="搜索店铺名称 / 分组"
          class="filter-bar__search"
          clearable
        />
        <ElSelect v-model="analysisStore.groupFilter" placeholder="分组" class="filter-bar__select">
          <ElOption value="all" label="全部分组" />
          <ElOption
            v-for="g in analysisStore.groups"
            :key="g.id"
            :value="g.id"
            :label="g.name"
          />
        </ElSelect>
        <ElSelect
          v-model="analysisStore.collectStatusFilter"
          placeholder="采集状态"
          class="filter-bar__select"
        >
          <ElOption value="all" label="全部状态" />
          <ElOption value="current" label="本次采集" />
          <ElOption value="collected" label="已采集" />
        </ElSelect>
        
        <ElSelect v-model="analysisStore.shopSortBy" placeholder="排序" class="filter-bar__select">
          <ElOption value="wantDelta" label="想要增量" />
          <ElOption value="viewDelta" label="浏览增量" />
          <ElOption value="totalWant" label="想要总数" />
          <ElOption value="totalView" label="浏览总数" />
          <ElOption value="lastScanAt" label="最新采集时间" />
        </ElSelect>
      </div>

      <!-- 批量操作栏 -->
      <div
        class="batch-bar"
        :class="{ 'batch-bar--active': selectedShopKeys.size > 0 }"
      >
        <div class="batch-bar__info">
          <template v-if="selectedShopKeys.size > 0">
            已选 {{ selectedShopKeys.size }} 个店铺
          </template>
          <template v-else>
            勾选店铺可进行批量操作
          </template>
        </div>
        <div v-if="selectedShopKeys.size > 0" class="batch-bar__actions">
          <ElButton
            type="primary"
            size="small"
            :icon="VideoPlay"
            @click="handleBatchCollectShops"
          >
            批量采集 ({{ selectedShopKeys.size }})
          </ElButton>
          <ElButton
            type="danger"
            size="small"
            :icon="Delete"
            @click="handleBatchDeleteShops"
          >
            批量删除 ({{ selectedShopKeys.size }})
          </ElButton>
          <ElButton size="small" @click="clearSelectedShops">取消选择</ElButton>
        </div>
      </div>

      <div class="shop-table">
        <div class="shop-table__head">
          <div class="col col--checkbox">
            <ElCheckbox
              :model-value="isAllSelected"
              :indeterminate="selectedShopKeys.size > 0 && !isAllSelected"
              @change="toggleSelectAll"
            />
          </div>
          <div class="col col--index">序号</div>
          <div class="col col--name">店铺信息</div>
          <div class="col col--group">分组</div>
          <div class="col col--num" v-if="columnVisibility.saleCount">商品数</div>
          <div class="col col--num" v-if="columnVisibility.collectedCount">采集数</div>
          <div class="col col--limit" v-if="columnVisibility.scanLimit">采集上限</div>
          <div class="col col--num" v-if="columnVisibility.totalWant">累计想要</div>
          <div class="col col--num" v-if="columnVisibility.totalView">累计浏览</div>
          <div class="col col--time" v-if="columnVisibility.lastScan">最后采集</div>
          <div class="col col--status">状态</div>
          <div class="col col--actions">操作</div>
        </div>

        <div v-if="analysisStore.shops.length === 0" class="shop-table__empty">
          暂无匹配的店铺
        </div>

        <div
          v-for="(shop, index) in analysisStore.shops"
          :key="shop.shopKey"
          class="shop-table__row"
        >
          <div class="col col--checkbox">
            <ElCheckbox
              :model-value="selectedShopKeys.has(shop.shopKey)"
              @change="toggleSelectShop(shop.shopKey)"
            />
          </div>
          <div class="col col--index">{{ index + 1 }}</div>
          <div class="col col--name">
            <div class="shop-avatar">
              <ElIcon :size="18"><Shop /></ElIcon>
            </div>
            <div class="shop-meta">
              <div class="shop-meta__name" :title="shop.shopName">{{ shop.shopName }}</div>
              <div class="shop-meta__sub">
                <a v-if="shop.shopUrl" :href="shop.shopUrl" target="_blank" class="shop-meta__link">
                  打开店铺主页
                </a>
                <span v-else class="shop-meta__link">{{ shop.shopKey }}</span>
              </div>
            </div>
          </div>
          <div class="col col--group">
            <ElSelect
              :model-value="String(shop.groupId || '')"
              size="small"
              class="group-select"
              placeholder="未分组"
              @change="(val: string) => analysisStore.assignShopGroup(shop.shopKey, val)"
            >
              <ElOption value="" label="未分组" />
              <ElOption
                v-for="g in analysisStore.groups"
                :key="g.id"
                :value="String(g.id)"
                :label="g.name"
              />
            </ElSelect>
          </div>
          <div class="col col--num" v-if="columnVisibility.saleCount">
            <ElTooltip :content="`上次: ${formatNumber((shop.onSaleCount || 0) - (shop.stats?.onSaleDelta || 0))}`" placement="top" :disabled="!shop.stats || shop.stats.onSaleDelta === undefined">
              <span class="num-text num-text--sale metric-clickable" @click="handleMetricClick(shop, 'itemCount')">{{ formatNumber(shop.onSaleCount || 0) }}</span>
            </ElTooltip>
            <span class="num-delta num-delta--sale" v-if="(shop.stats?.onSaleDelta || 0) > 0">
              +{{ formatNumber(shop.stats.onSaleDelta) }}
            </span>
            <span class="num-delta num-delta--sale-neg" v-else-if="(shop.stats?.onSaleDelta || 0) < 0">
              {{ formatNumber(shop.stats.onSaleDelta) }}
            </span>
            <span class="num-delta num-delta--zero" v-else-if="shop.stats?.onSaleDelta === 0">
              +0
            </span>
          </div>
          <div class="col col--num" v-if="columnVisibility.collectedCount">
            <span class="num-text">{{ formatNumber(shop.itemCount || shop.items?.length || 0) }}</span>
          </div>
          <div class="col col--limit" v-if="columnVisibility.scanLimit">
            <template v-if="editingShopLimit === shop.shopKey">
              <ElInputNumber
                v-model="editingLimitValue"
                :min="0"
                :max="9999"
                size="small"
                controls-position="right"
                style="width: 80px"
                @blur="cancelEditLimit"
                @keyup.enter="saveShopLimit(shop.shopKey)"
                @keyup.escape="cancelEditLimit"
                autofocus
              />
            </template>
            <template v-else>
              <span
                class="limit-text"
                :class="{ 'limit-text--custom': shop.scanLimit !== null, 'limit-text--default': shop.scanLimit === null }"
                :title="shop.scanLimit !== null ? '点击修改自定义上限' : '使用全局默认值'"
                @click.stop="startEditLimit(shop.shopKey, shop.scanLimit ?? analysisStore.config.defaultScanLimit)"
              >
                {{ shop.scanLimit !== null ? (shop.scanLimit === 0 ? '无限制' : shop.scanLimit) : '默认（' + (analysisStore.config.defaultScanLimit === 0 ? '不限制' : analysisStore.config.defaultScanLimit) + '）' }}
              </span>
            </template>
          </div>
          <div class="col col--num" v-if="columnVisibility.totalWant">
            <ElTooltip :content="`上次: ${formatNumber((shop.stats?.totalWant || 0) - (shop.stats?.wantDelta || 0))}`" placement="top" :disabled="!shop.stats || shop.stats.wantDelta === undefined">
              <span class="num-text num-text--want metric-clickable" @click="handleMetricClick(shop, 'totalWant')">
                {{ formatNumber(shop.stats?.totalWant || 0) }}
              </span>
            </ElTooltip>
            <span class="num-delta num-delta--want" v-if="(shop.stats?.wantDelta || 0) > 0">
              +{{ formatNumber(shop.stats.wantDelta) }}
            </span>
            <span class="num-delta num-delta--zero" v-else>
              +0
            </span>
          </div>
          <div class="col col--num" v-if="columnVisibility.totalView">
            <ElTooltip :content="`上次: ${formatNumber((shop.stats?.totalView || 0) - (shop.stats?.viewDelta || 0))}`" placement="top" :disabled="!shop.stats || shop.stats.viewDelta === undefined">
              <span class="num-text num-text--view metric-clickable" @click="handleMetricClick(shop, 'totalView')">
                {{ formatNumber(shop.stats?.totalView || 0) }}
              </span>
            </ElTooltip>
            <span class="num-delta num-delta--view" v-if="(shop.stats?.viewDelta || 0) > 0">
              +{{ formatNumber(shop.stats.viewDelta) }}
            </span>
            <span class="num-delta num-delta--zero" v-else>
              +0
            </span>
          </div>
          <div class="col col--time" v-if="columnVisibility.lastScan">
            <span class="time-text">
              {{ shop.lastScanDisplay || formatDateTime(shop.lastScanAt) || '—' }}
            </span>
          </div>
          <div class="col col--status">
            <span
              class="status-pill"
              :class="[
                `status-pill--${getShopStatusKind(shop)}`,
                { 'status-pill--live': getShopTaskStatus(shop.shopKey) === 'running' || getShopTaskStatus(shop.shopKey) === 'queued' }
              ]"
            >
              <span class="status-pill__dot"></span>
              {{ getShopStatusLabel(shop) }}
            </span>
          </div>
          <div class="col col--actions">
            <button class="row-btn" title="查看详情" @click="openShopDetail(shop)">
              <ElIcon><View /></ElIcon>
            </button>
            <button class="row-btn" title="重新采集" @click="handleCollectShop(shop)">
              <ElIcon><Refresh /></ElIcon>
            </button>
            <button class="row-btn" title="复制链接" @click="handleCopyShopLink(shop)">
              <ElIcon><CopyDocument /></ElIcon>
            </button>
            <button class="row-btn" title="重命名" @click="openRename(shop)">
              <ElIcon><Edit /></ElIcon>
            </button>
            <button class="row-btn row-btn--danger" title="删除" @click="handleDeleteShop(shop)">
              <ElIcon><Delete /></ElIcon>
            </button>
          </div>
        </div>
      </div>
    </section>

    <!-- 商品详情抽屉 -->
    <ElDrawer v-model="showShopDetail" size="900px" direction="rtl" :with-header="false">
      <div class="detail-drawer" v-if="currentShop">
        <header class="detail-drawer__head">
          <div>
            <div class="detail-drawer__title">{{ currentShop.shopName }}</div>
            <div class="detail-drawer__meta">
              <span>录入: {{ currentShop.createdAtDisplay || currentShop.createdAt }}</span>
              <span>·</span>
              <span>扫描: {{ currentShop.lastScanDisplay || currentShop.lastScanAt }}</span>
              <span>·</span>
              <span>在售 {{ currentShop.onSaleCount || 0 }} 件</span>
              <span>·</span>
              <span>采集 {{ currentShop.itemCount || 0 }} 件</span>
            </div>
          </div>
          <button class="row-btn row-btn--close" @click="showShopDetail = false">×</button>
        </header>

        <div class="detail-drawer__body">
          <div class="detail-cards">
            <div class="detail-stat detail-stat--want">
              <div class="detail-stat__value">{{ formatNumber(currentShop.stats?.totalWant || 0) }}</div>
              <div class="detail-stat__label">店铺总想要</div>
              <div class="detail-stat__delta" v-if="(currentShop.stats?.wantDelta || 0) > 0">
                +{{ formatNumber(currentShop.stats.wantDelta) }}
              </div>
            </div>
            <div class="detail-stat detail-stat--view">
              <div class="detail-stat__value">{{ formatNumber(currentShop.stats?.totalView || 0) }}</div>
              <div class="detail-stat__label">店铺总浏览</div>
              <div class="detail-stat__delta" v-if="(currentShop.stats?.viewDelta || 0) > 0">
                +{{ formatNumber(currentShop.stats.viewDelta) }}
              </div>
            </div>
            <div class="detail-stat detail-stat--rate">
              <div class="detail-stat__value">
                {{ getInquiryRate(currentShop.stats?.totalWant || 0, currentShop.stats?.totalView || 0) }}
              </div>
              <div class="detail-stat__label">询单率</div>
              <div class="detail-stat__delta" v-if="(currentShop.stats?.inquiryRateDelta || 0) > 0">
                +{{ currentShop.stats?.inquiryRateDelta?.toFixed(2) }}%
              </div>
              <div class="detail-stat__delta detail-stat__delta--neg" v-else-if="(currentShop.stats?.inquiryRateDelta || 0) < 0">
                {{ currentShop.stats?.inquiryRateDelta?.toFixed(2) }}%
              </div>
            </div>
          </div>

          <div class="detail-split">
            <div class="detail-list">
              <div class="detail-list__head">
                <span class="detail-list__title">商品列表</span>
                <div class="detail-list__filters">
                  <ElSelect v-model="timeFilter" size="small" style="width: 130px" placeholder="时间筛选">
                    <ElOption value="all" label="全部时间" />
                    <ElOption value="latest" label="本次采集" />
                    <ElOption value="previous" label="之前采集" />
                    <ElOption value="7d" label="最近7天" />
                    <ElOption value="30d" label="最近30天" />
                  </ElSelect>
                  <ElSelect v-model="analysisStore.itemSort" size="small" style="width: 130px">
                    <ElOption value="wantDelta" label="按想要增量" />
                    <ElOption value="viewDelta" label="按浏览增量" />
                    <ElOption value="wantCount" label="按想要数" />
                    <ElOption value="viewCount" label="按浏览数" />
                    <ElOption value="inquiryRate" label="按询单率" />
                    <ElOption value="capturedAt" label="按采集时间" />
                  </ElSelect>
                </div>
              </div>
              <div class="detail-list__body">
                <div
                  v-for="(item, idx) in filteredShopItems"
                  :key="item.itemId"
                  class="detail-item"
                  :class="{
                    active: analysisStore.selectedItemId === item.itemId,
                    selected: selectedItemIds.has(item.itemId),
                  }"
                  @click="handleSelectItem(item.itemId, $event)"
                >
                  <button
                    class="detail-item__cart-btn"
                    :class="{ 'detail-item__cart-btn--added': cart.ids.has(item.itemId) }"
                    :title="cart.ids.has(item.itemId) ? '从收集篮移除' : '加入收集篮'"
                    @click="handleToggleCart(item, $event)"
                  >
                    <ElIcon><Check v-if="cart.ids.has(item.itemId)" /><Plus v-else /></ElIcon>
                  </button>
                  <div class="detail-item__head">
                    <span class="detail-item__index">{{ idx + 1 }}</span>
                    <div class="detail-item__title">{{ item.title }}</div>
                    <div class="detail-item__time">
                      {{ getItemCaptureTime(item.itemId) }}
                    </div>
                  </div>
                  <div class="detail-item__row">
                    <div class="mini-stat mini-stat--want">
                      <span class="mini-stat__label">想要数</span>
                      <span class="mini-stat__value">{{ formatNumber(item.wantCount) }}</span>
                      <span class="mini-stat__delta" v-if="getItemDelta(item.itemId).wantDelta > 0">
                        +{{ getItemDelta(item.itemId).wantDelta }}
                      </span>
                    </div>
                    <div class="mini-stat mini-stat--view">
                      <span class="mini-stat__label">浏览数</span>
                      <span class="mini-stat__value">{{ formatNumber(item.viewCount) }}</span>
                      <span class="mini-stat__delta" v-if="getItemDelta(item.itemId).viewDelta > 0">
                        +{{ getItemDelta(item.itemId).viewDelta }}
                      </span>
                    </div>
                    <div class="mini-stat mini-stat--rate">
                      <span class="mini-stat__label">询单率</span>
                      <span class="mini-stat__value">
                        {{ getInquiryRate(item.wantCount, item.viewCount) }}
                      </span>
                    </div>
                    <button
                      class="detail-item__del-btn"
                      title="删除商品"
                      @click.stop="handleDeleteShopItem(item)"
                    >
                      <ElIcon><Delete /></ElIcon>
                    </button>
                  </div>
                </div>
              </div>

              <!-- 商品批量操作栏 -->
              <div
                class="item-batch-bar"
                :class="{ 'item-batch-bar--active': selectedItemIds.size > 0 }"
              >
                <div class="item-batch-bar__info">
                  <template v-if="selectedItemIds.size > 0">
                    已选 {{ selectedItemIds.size }} 件商品
                  </template>
                  <template v-else>
                    Ctrl+点击可多选商品
                  </template>
                </div>
                <div v-if="selectedItemIds.size > 0" class="item-batch-bar__actions">
                  <ElButton
                    type="danger"
                    size="small"
                    :icon="Delete"
                    @click="handleBatchDeleteItems"
                  >
                    批量删除 ({{ selectedItemIds.size }})
                  </ElButton>
                  <ElButton size="small" @click="clearSelectedItems">取消选择</ElButton>
                </div>
              </div>
            </div>

            <div class="detail-chart" v-if="currentItem">
              <div class="detail-chart__head">
                <div class="detail-chart__item-bar">
                  <div class="detail-chart__item-title" :title="currentItem.title">
                    {{ currentItem.title }}
                  </div>
                  <div class="detail-chart__item-actions">
                    <ElButton
                      size="small"
                      :icon="CopyDocument"
                      title="复制商品链接"
                      @click="copyCurrentItemLink"
                    >复制链接</ElButton>
                    <ElButton
                      size="small"
                      type="primary"
                      :icon="Link"
                      title="在新标签页打开"
                      @click="openCurrentItemLink"
                    >打开商品</ElButton>
                    <ElButton
                      size="small"
                      :icon="Clock"
                      title="查看历史记录"
                      @click="showItemHistory = true"
                    >历史记录</ElButton>
                  </div>
                </div>
                <div class="detail-chart__title-row">
                  <div class="chart-controls-left">
                    <span class="ctrl-label">图表模式</span>
                    <button
                      class="seg-btn"
                      :class="{ active: chartMode === 'increment' }"
                      @click="chartMode = 'increment'"
                    >增量</button>
                    <button
                      class="seg-btn"
                      :class="{ active: chartMode === 'cumulative' }"
                      @click="chartMode = 'cumulative'"
                    >累计</button>
                  </div>
                  <div class="chart-controls-right">
                    <span class="ctrl-label">时间范围</span>
                    <button
                      class="seg-btn"
                      :class="{ active: timeRange === '7' }"
                      @click="timeRange = '7'"
                    >最近7次</button>
                    <button
                      class="seg-btn"
                      :class="{ active: timeRange === 'all' }"
                      @click="timeRange = 'all'"
                    >全部</button>
                  </div>
                </div>
              </div>
              <div class="detail-chart__body">
                <div class="charts-wrapper">
                  <!-- 想要数图表 -->
                  <div class="single-chart">
                    <div class="chart-header">
                      <span class="chart-dot chart-dot--want"></span>
                      <span class="chart-title">想要数</span>
                    </div>
                    <div class="chart-container">
                      <div v-if="wantTrendData.length" ref="wantChartRef" style="width:100%;height:260px"></div>
                      <div v-else class="chart-empty">暂无数据</div>
                    </div>
                  </div>

                  <!-- 浏览数图表 -->
                  <div class="single-chart">
                    <div class="chart-header">
                      <span class="chart-dot chart-dot--view"></span>
                      <span class="chart-title">浏览数</span>
                    </div>
                    <div class="chart-container">
                      <div v-if="viewTrendData.length" ref="viewChartRef" style="width:100%;height:260px"></div>
                      <div v-else class="chart-empty">暂无数据</div>
                    </div>
                  </div>
                </div>
              </div>
            </div>
            <div class="detail-chart detail-chart--empty" v-else>
              <p>从左侧选择一个商品以查看详情和趋势图</p>
            </div>
          </div>
        </div>
      </div>
    </ElDrawer>

    <!-- 弹窗 -->
    <RecordsModal v-model="showRecords" @deleted="handleRecordsDeleted" />
    <MetricHistoryModal
      v-model="showMetricHistory"
      :snapshots="metricHistoryShop?.snapshots || []"
      :metric-type="metricHistoryType"
      :shop-name="metricHistoryShop?.shopName || ''"
    />
    <GroupManager :visible="showGroupManager" @update:visible="showGroupManager = $event" />

    <!-- 商品历史记录弹窗 -->
    <ElDialog v-model="showItemHistory" title="商品历史记录" width="700px" :close-on-click-modal="false">
      <template v-if="currentHistory?.records?.length">
        <div class="history-summary">
          <div class="history-summary__title">{{ currentHistory.title }}</div>
          <div class="history-summary__stats">
            <span class="history-summary__item">最新想要: {{ currentHistory.latestWant }}</span>
            <span class="history-summary__item">最新浏览: {{ currentHistory.latestView }}</span>
            <span class="history-summary__item">记录数: {{ currentHistory.records.length }} 次</span>
          </div>
        </div>
        <ElTable :data="[...currentHistory.records].reverse()" stripe style="width: 100%" size="small">
          <ElTableColumn type="index" label="序号" width="60" align="center" />
          <ElTableColumn prop="capturedAtDisplay" label="采集时间" width="140" />
          <ElTableColumn prop="wantCount" label="想要数" width="90" align="center" />
          <ElTableColumn label="想要增量" width="90" align="center">
            <template #default="{ row }">
              <span :style="wantDeltaStyle(row.wantDelta)">
                {{ row.wantDelta > 0 ? "+" + row.wantDelta : row.wantDelta }}
              </span>
            </template>
          </ElTableColumn>
          <ElTableColumn prop="viewCount" label="浏览数" width="90" align="center" />
          <ElTableColumn label="浏览增量" width="90" align="center">
            <template #default="{ row }">
              <span :style="viewDeltaStyle(row.viewDelta)">
                {{ row.viewDelta > 0 ? "+" + row.viewDelta : row.viewDelta }}
              </span>
            </template>
          </ElTableColumn>
          <ElTableColumn label="询单率" width="100" align="center">
            <template #default="{ row }">
              {{ row.inquiryRateDisplay || "-" }}
            </template>
          </ElTableColumn>
          <ElTableColumn label="询单率增量" width="100" align="center">
            <template #default="{ row }">
              <span v-if="row.inquiryRateDelta != null" :style="{ color: row.inquiryRateDelta > 0 ? '#8b5cf6' : '#9ca3af' }">
                {{ row.inquiryRateDelta > 0 ? "+" + row.inquiryRateDelta.toFixed(2) : row.inquiryRateDelta.toFixed(2) }}%
              </span>
              <span v-else>-</span>
            </template>
          </ElTableColumn>
        </ElTable>
      </template>
      <div v-else class="history-empty">
        <p>暂无历史记录</p>
      </div>
      <template #footer>
        <ElButton @click="showItemHistory = false">关闭</ElButton>
      </template>
    </ElDialog>

    <ElDrawer v-model="showLinkManager" title="管理采集链接" size="600px" direction="rtl">
      <LinkManager
        :links="collectStore.shopLinks"
        @collect="handleLinkManagerCollect"
        @batch-run="handleLinkManagerBatchCollect"
      />
    </ElDrawer>

    <!-- 批量添加对话框 -->
    <ElDialog v-model="showBatchAdd" title="批量添加店铺" width="520px" :close-on-click-modal="false">
      <p class="batch-dialog-hint">每行一个链接，自动去重、忽略空行</p>
      <ElInput
        v-model="batchAddText"
        type="textarea"
        :rows="10"
        placeholder="https://www.goofish.com/shop?userId=xxx&#10;https://www.goofish.com/shop?userId=yyy"
      />
      <template #footer>
        <ElButton @click="showBatchAdd = false">取消</ElButton>
        <ElButton type="primary" :disabled="!batchAddText.trim()" @click="handleBatchAddShops">
          添加
        </ElButton>
      </template>
    </ElDialog>

    <ElDialog v-model="showRename" title="重命名店铺" width="420px">
      <ElInput v-model="renameForm.name" placeholder="请输入新的店铺名称" />
      <template #footer>
        <ElButton @click="showRename = false">取消</ElButton>
        <ElButton type="primary" @click="submitRename">保存</ElButton>
      </template>
    </ElDialog>

    <!-- 采集设置 Drawer -->
    <ElDrawer v-model="showSettings" title="采集设置" size="650px" direction="rtl" @open="openSettings">
      <div class="settings-drawer">
        <div class="settings-section">
          <h3 class="settings-section__title">全局默认值</h3>
          <p class="settings-section__desc">所有店铺默认的采集上限，店铺可单独覆盖此值</p>
          <div class="settings-default-row">
            <label class="settings-label">单店采集上限</label>
            <ElInputNumber
              v-model="settingsDefaultLimit"
              :min="0"
              :max="9999"
              style="width: 140px"
            />
            <span class="settings-hint">0 = 不限制</span>
          </div>
        </div>

        <ElDivider />

        <div class="settings-section">
          <div class="settings-section__head">
            <h3 class="settings-section__title">店铺单独设置</h3>
            <ElTag v-if="analysisStore.shops.some(s => s.scanLimit !== null)" type="warning" size="small" effect="plain">
              有店铺已自定义
            </ElTag>
          </div>
          <div class="settings-shop-table">
            <div class="settings-shop-table__head">
              <div class="s-col s-col--name">店铺名称</div>
              <div class="s-col s-col--count">在售商品</div>
              <div class="s-col s-col--limit">采集上限</div>
              <div class="s-col s-col--action">操作</div>
            </div>
            <div v-if="analysisStore.shops.length === 0" class="settings-shop-table__empty">
              暂无店铺
            </div>
            <div
              v-for="shop in analysisStore.shops"
              :key="shop.shopKey"
              class="settings-shop-table__row"
            >
              <div class="s-col s-col--name" :title="shop.shopName">{{ shop.shopName }}</div>
              <div class="s-col s-col--count">{{ shop.itemCount || shop.items?.length || 0 }}</div>
              <div class="s-col s-col--limit">
                <template v-if="editingShopLimit === shop.shopKey">
                  <ElInputNumber
                    v-model="editingLimitValue"
                    :min="0"
                    :max="9999"
                    size="small"
                    controls-position="right"
                    style="width: 100px"
                    @blur="cancelEditLimit"
                    @keyup.enter="saveShopLimit(shop.shopKey)"
                    @keyup.escape="cancelEditLimit"
                    autofocus
                  />
                </template>
                <template v-else>
                  <span
                    class="s-limit-text"
                    :class="{ 's-limit-text--custom': shop.scanLimit !== null }"
                  >
                    {{ shop.scanLimit !== null ? (shop.scanLimit === 0 ? '无限制' : shop.scanLimit) : '默认（' + (analysisStore.config.defaultScanLimit === 0 ? '不限制' : analysisStore.config.defaultScanLimit) + '）' }}
                  </span>
                </template>
              </div>
              <div class="s-col s-col--action">
                <ElButton
                  v-if="shop.scanLimit !== null"
                  size="small"
                  text
                  type="warning"
                  @click="resetShopLimit(shop.shopKey)"
                >恢复默认</ElButton>
                <ElButton
                  v-else
                  size="small"
                  text
                  type="primary"
                  @click="startEditLimit(shop.shopKey, analysisStore.config.defaultScanLimit)"
                >自定义</ElButton>
              </div>
            </div>
          </div>
        </div>

        <div class="settings-footer">
          <ElButton @click="showSettings = false">取消</ElButton>
          <ElButton type="primary" @click="saveSettings">保存全局默认</ElButton>
        </div>
      </div>
    </ElDrawer>

    <ItemCartFloat />
  </div>
</template>

<style lang="scss" scoped>
@use 'sass:color';
$hero-from: #1e3a5f;
$hero-to: #2c4a78;
$accent: #3b82f6;
$accent-soft: #eff6ff;
$bg: #f5f7fa;
$card: #ffffff;
$border: #e4e7ed;
$text: #1f2937;
$text-light: #6b7280;
$text-muted: #9ca3af;

.shops-page {
  min-height: 100%;
  background: $bg;
  margin: -20px;
  padding: 0 0 24px;
  display: flex;
  flex-direction: column;
}

.page-hero {
  background: linear-gradient(135deg, $hero-from 0%, $hero-to 100%);
  color: #fff;
  padding: 22px 28px 24px;
  border-bottom: 1px solid rgba(255, 255, 255, 0.06);

  &__inner {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 16px;
    flex-wrap: wrap;
  }

  &__brand {
    display: flex;
    align-items: center;
    gap: 14px;
  }

  &__logo {
    width: 44px;
    height: 44px;
    border-radius: 10px;
    background: rgba(255, 255, 255, 0.14);
    display: flex;
    align-items: center;
    justify-content: center;
    color: #fff;
  }

  &__title {
    margin: 0;
    font-size: 20px;
    font-weight: 600;
    letter-spacing: 0.5px;
  }

  &__subtitle {
    margin: 4px 0 0;
    font-size: 12px;
    color: rgba(255, 255, 255, 0.72);
  }

  &__actions {
    display: flex;
    align-items: center;
    gap: 8px;
    flex-wrap: wrap;
  }
}

.hero-btn {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  height: 34px;
  padding: 0 14px;
  border-radius: 6px;
  font-size: 13px;
  cursor: pointer;
  border: 1px solid transparent;
  transition: all 0.18s;

  &--ghost {
    background: rgba(255, 255, 255, 0.08);
    color: rgba(255, 255, 255, 0.92);
    border-color: rgba(255, 255, 255, 0.18);

    &:hover {
      background: rgba(255, 255, 255, 0.16);
      border-color: rgba(255, 255, 255, 0.32);
    }
  }

  &--primary {
    background: $accent;
    color: #fff;
    border-color: $accent;

    &:hover {
      background: #2563eb;
      border-color: #2563eb;
    }
  }
}

.section {
  padding: 18px 28px 0;

  &__head {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 12px;
    gap: 10px;
    flex-wrap: wrap;
  }

  &__title {
    margin: 0;
    font-size: 15px;
    font-weight: 600;
    color: $text;
    position: relative;
    padding-left: 10px;

    &::before {
      content: '';
      position: absolute;
      left: 0;
      top: 4px;
      bottom: 4px;
      width: 3px;
      border-radius: 2px;
      background: $accent;
    }
  }

  &__update {
    font-size: 12px;
    color: $text-muted;
  }

  &__tools {
    display: flex;
    gap: 6px;
  }
}

.tool-btn {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  height: 30px;
  padding: 0 12px;
  border-radius: 5px;
  background: $card;
  border: 1px solid $border;
  color: $text-light;
  font-size: 12px;
  cursor: pointer;
  transition: all 0.18s;

  &:hover {
    color: $accent;
    border-color: $accent;
    background: $accent-soft;
  }
}

/* 统计卡片 */
.stats-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 14px;
}

.stat-card {
  background: $card;
  border: 1px solid $border;
  border-radius: 10px;
  padding: 18px 20px;
  display: flex;
  align-items: center;
  gap: 14px;
  transition: all 0.2s;
  position: relative;
  overflow: hidden;

  &:hover {
    box-shadow: 0 4px 16px rgba(15, 23, 42, 0.06);
    transform: translateY(-1px);
  }

  &__icon {
    width: 48px;
    height: 48px;
    border-radius: 10px;
    display: flex;
    align-items: center;
    justify-content: center;
    color: #fff;
    flex-shrink: 0;
  }

  &__body {
    min-width: 0;
  }

  &__value {
    font-size: 24px;
    font-weight: 700;
    color: $text;
    line-height: 1.1;
  }

  &__label {
    font-size: 12px;
    color: $text-light;
    margin-top: 4px;
  }

  &__delta {
    font-size: 14px;
    font-weight: 500;
    margin-left: 6px;

    &--neg {
      color: var(--el-color-danger);
    }
    &--zero {
      color: $text-muted;
      font-weight: 400;
    }
  }

  &--blue &__icon {
    background: linear-gradient(135deg, #3b82f6 0%, #6366f1 100%);
  }
  &--green &__icon {
    background: linear-gradient(135deg, #10b981 0%, #34d399 100%);
  }
  &--orange &__icon {
    background: linear-gradient(135deg, #f59e0b 0%, #fb923c 100%);
  }
  &--purple &__icon {
    background: linear-gradient(135deg, #8b5cf6 0%, #a78bfa 100%);
  }
}

/* 筛选栏 */
.filter-bar {
  display: grid;
  grid-template-columns: minmax(220px, 1.3fr) repeat(3, minmax(140px, 1fr));
  gap: 10px;
  background: $card;
  border: 1px solid $border;
  border-radius: 10px 10px 0 0;
  padding: 14px;
  border-bottom: none;

  &__search {
    width: 100%;
  }

  :deep(.el-input__wrapper),
  :deep(.el-select .el-input__wrapper) {
    background: #f9fafb;
  }
}

/* 店铺表格 */
.shop-table {
  background: $card;
  border: 1px solid $border;
  border-radius: 0 0 10px 10px;
  overflow-x: auto;
  overflow-y: hidden;

  &__head,
  &__row {
    display: grid;
    grid-template-columns: 44px 52px minmax(220px, 2.2fr) 130px 90px 90px 100px 130px 130px 150px 110px 130px;
    gap: 10px;
    padding: 12px 16px;
    align-items: center;
  }

  &__head {
    background: #f9fafb;
    border-bottom: 1px solid $border;
    font-size: 12px;
    color: $text-light;
    font-weight: 500;
  }

  &__row {
    border-bottom: 1px solid #f3f4f6;
    transition: background 0.15s;

    &:last-child {
      border-bottom: none;
    }

    &:hover {
      background: #fafbfc;
    }
  }

  &__empty {
    padding: 60px 0;
    text-align: center;
    color: $text-muted;
    font-size: 13px;
  }
}

.col {
  min-width: 0;
  font-size: 13px;
  color: $text;

  &--checkbox {
    display: flex;
    align-items: center;
    justify-content: center;
  }

  &--index {
    text-align: center;
    color: $text-light;
    font-size: 12px;
  }

  &--name {
    display: flex;
    align-items: center;
    gap: 10px;
  }

  &--num {
    display: flex;
    align-items: baseline;
    gap: 6px;
  }

  &--limit {
    display: flex;
    align-items: center;
    gap: 4px;
    cursor: pointer;
  }

  &--actions {
    display: flex;
    gap: 4px;
    justify-content: flex-end;
  }
}

.shop-avatar {
  width: 36px;
  height: 36px;
  border-radius: 8px;
  background: linear-gradient(135deg, #dbeafe 0%, #bfdbfe 100%);
  color: $accent;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}

.shop-meta {
  min-width: 0;

  &__name {
    font-weight: 600;
    color: $text;
    font-size: 13px;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }

  &__sub {
    margin-top: 2px;
    font-size: 11px;
    color: $text-muted;
  }

  &__link {
    color: $accent;
    text-decoration: none;

    &:hover {
      text-decoration: underline;
    }
  }
}

.group-select {
  width: 100%;
}

.num-text {
  font-weight: 600;
  font-size: 13px;
  color: $text;

  &.metric-clickable {
    cursor: pointer;
    transition: color 0.15s;

    &:hover {
      color: $accent;
    }
  }

  &--want {
    color: #ef4444;
  }
  &--view {
    color: #10b981;
  }
  &--sale {
    color: #8b5cf6;
  }
}

.num-delta {
  font-size: 11px;

  &--want {
    color: #ef4444;
  }
  &--view {
    color: #10b981;
  }
  &--sale {
    color: #8b5cf6;
  }
  &--sale-neg {
    color: #dc2626;
  }
  &--zero {
    color: #9ca3af;
  }
}

.limit-text {
  font-size: 13px;
  font-weight: 500;
  padding: 2px 6px;
  border-radius: 4px;
  cursor: pointer;
  transition: all 0.15s;

  &--default {
    color: $text-muted;
  }

  &--custom {
    color: $text;
    font-weight: 600;

    &::after {
      content: '*';
      color: $accent;
      margin-left: 2px;
    }
  }

  &:hover {
    background: #f3f4f6;
  }
}

.time-text {
  font-size: 12px;
  color: $text-light;
}

.status-pill {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  font-size: 11px;
  padding: 3px 10px;
  border-radius: 12px;
  font-weight: 500;

  &__dot {
    width: 6px;
    height: 6px;
    border-radius: 50%;
    display: inline-block;
  }

  &--success {
    background: #ecfdf5;
    color: #059669;

    .status-pill__dot {
      background: #10b981;
    }
  }
  &--warn {
    background: #fffbeb;
    color: #d97706;

    .status-pill__dot {
      background: #f59e0b;
    }
  }
  &--danger {
    background: #fef2f2;
    color: #dc2626;

    .status-pill__dot {
      background: #ef4444;
    }
  }
  &--default {
    background: #f3f4f6;
    color: #6b7280;

    .status-pill__dot {
      background: #9ca3af;
    }
  }
}

.batch-bar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding: 10px 16px;
  background: #f9fafb;
  border: 1px solid $border;
  border-top: none;
  transition: all 0.2s;

  &--active {
    background: $accent-soft;
    border-color: color.adjust($accent, $lightness: 25%);
  }

  &__info {
    font-size: 13px;
    color: $text-light;
  }

  &__actions {
    display: flex;
    gap: 8px;
  }
}

.status-pill--live {
  animation: status-pulse 1.4s ease-in-out infinite;
}

.status-pill--running {
  background: $accent-soft;
  color: $accent;

  .status-pill__dot {
    background: $accent;
  }
}

.status-pill--queued {
  background: #fffbeb;
  color: #d97706;

  .status-pill__dot {
    background: #f59e0b;
  }
}

.batch-dialog-hint {
  margin: 0 0 12px;
  color: $text-light;
  font-size: 12px;
}

.history-summary {
  padding: 12px 16px;
  margin-bottom: 16px;
  background: #f9fafb;
  border: 1px solid $border;
  border-radius: 8px;
  font-size: 13px;
  color: $text;

  &__title {
    display: -webkit-box;
    -webkit-line-clamp: 3;
    -webkit-box-orient: vertical;
    overflow: hidden;
    line-height: 1.5;
    margin-bottom: 10px;
    word-break: break-all;
    font-weight: 500;
  }

  &__stats {
    display: flex;
    gap: 20px;
    flex-wrap: wrap;
  }

  &__item {
    white-space: nowrap;
    color: $text-light;
  }
}

.history-empty {
  padding: 60px 0;
  text-align: center;
  color: $text-muted;
  font-size: 13px;
}

@keyframes status-pulse {
  0%, 100% { opacity: 1; transform: scale(1); }
  50% { opacity: 0.6; transform: scale(1.05); }
}

.row-btn {
  width: 28px;
  height: 28px;
  border-radius: 5px;
  border: 1px solid $border;
  background: $card;
  color: $text-light;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  transition: all 0.15s;

  &:hover {
    color: $accent;
    border-color: $accent;
    background: $accent-soft;
  }

  &--close {
    width: 32px;
    height: 32px;
    font-size: 22px;
    border: none;
    background: transparent;
  }

  &--danger:hover {
    color: #ef4444;
    border-color: #ef4444;
    background: #fef2f2;
  }
}

/* 详情抽屉 */
.detail-drawer {
  display: flex;
  flex-direction: column;
  height: 100%;

  &__head {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 18px 22px;
    border-bottom: 1px solid $border;
  }

  &__title {
    font-size: 16px;
    font-weight: 600;
    color: $text;
  }

  &__meta {
    margin-top: 4px;
    font-size: 12px;
    color: $text-muted;
    display: flex;
    gap: 6px;
  }

  &__body {
    flex: 1;
    overflow: auto;
    padding: 18px 22px 22px;
    display: flex;
    flex-direction: column;
    gap: 16px;
  }
}

.detail-cards {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 12px;
}

.detail-stat {
  text-align: center;
  padding: 14px 10px;
  border-radius: 8px;

  &__value {
    font-size: 22px;
    font-weight: 700;
  }

  &__label {
    margin-top: 4px;
    font-size: 12px;
    color: $text-light;
  }

  &__delta {
    margin-top: 2px;
    font-size: 12px;
  }

  &--want {
    background: #fef2f2;
    .detail-stat__value,
    .detail-stat__delta { color: #ef4444; }
  }
  &--view {
    background: #ecfdf5;
    .detail-stat__value,
    .detail-stat__delta { color: #10b981; }
  }
  &--rate {
    background: #f5f3ff;
    .detail-stat__value { color: #8b5cf6; }
    .detail-stat__delta { color: #8b5cf6; }
  }

  &__delta--neg {
    color: #dc2626 !important;
  }
}

.detail-split {
  display: grid;
  grid-template-columns: 1fr 1.2fr;
  gap: 12px;
  min-height: 360px;
}

.detail-list,
.detail-chart {
  background: $card;
  border: 1px solid $border;
  border-radius: 8px;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.detail-list {
  &__head {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 10px 12px;
    border-bottom: 1px solid $border;
    background: #fafbfc;
  }

  &__filters {
    display: flex;
    gap: 8px;
    align-items: center;
  }

  &__title {
    font-size: 13px;
    font-weight: 600;
    color: $text;
  }

  &__body {
    flex: 1;
    overflow-y: auto;
    max-height: 480px;
  }
}

.detail-item {
  padding: 10px 12px;
  border-bottom: 1px solid #f3f4f6;
  cursor: pointer;
  transition: background 0.15s;
  position: relative;

  &:hover {
    background: #fafbfc;
  }

  &:hover .detail-item__cart-btn {
    opacity: 1;
  }

  &.active {
    background: $accent-soft;
    border-left: 3px solid $accent;
    padding-left: 9px;

    .detail-item__index {
      background: $accent;
      color: #fff;
    }
  }

  &__head {
    display: flex;
    align-items: flex-start;
    gap: 6px;
    margin-bottom: 6px;
    padding-right: 28px;
  }

  &__time {
    font-size: 11px;
    color: var(--el-text-color-placeholder);
    margin-top: 1px;
  }

  &__index {
    flex-shrink: 0;
    min-width: 18px;
    height: 18px;
    padding: 0 5px;
    border-radius: 9px;
    background: #f1f5f9;
    color: $text-light;
    font-size: 11px;
    font-weight: 600;
    line-height: 18px;
    text-align: center;
  }

  &__title {
    flex: 1;
    min-width: 0;
    font-size: 12px;
    font-weight: 500;
    color: $text;
    line-height: 1.4;
    display: -webkit-box;
    -webkit-line-clamp: 2;
    -webkit-box-orient: vertical;
    overflow: hidden;
  }

  &__row {
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    gap: 6px;
  }

  &__cart-btn {
    position: absolute;
    top: 6px;
    right: 6px;
    width: 22px;
    height: 22px;
    border-radius: 50%;
    border: 1px solid $border;
    background: #fff;
    color: $text-light;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    cursor: pointer;
    padding: 0;
    opacity: 0.55;
    transition: all 0.15s;

    .el-icon {
      font-size: 13px;
    }

    &:hover {
      opacity: 1;
      border-color: $accent;
      color: $accent;
      background: $accent-soft;
    }

    &--added {
      opacity: 1;
      border-color: #10b981;
      background: #ecfdf5;
      color: #10b981;

      &:hover {
        border-color: #ef4444;
        background: #fef2f2;
        color: #ef4444;
      }
    }
  }

  &__del-btn {
    position: absolute;
    bottom: 6px;
    right: 6px;
    width: 22px;
    height: 22px;
    border-radius: 50%;
    border: 1px solid $border;
    background: #fff;
    color: $text-light;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    cursor: pointer;
    padding: 0;
    opacity: 0;
    transition: all 0.15s;

    .el-icon {
      font-size: 13px;
    }

    &:hover {
      opacity: 1;
      border-color: #ef4444;
      color: #ef4444;
      background: #fef2f2;
    }
  }
}

.detail-item:hover .detail-item__del-btn {
  opacity: 0.55;
}

.detail-item.selected {
  background: #f0f7ff;
  border-left: 3px solid #3b82f6;
  padding-left: 9px;

  .detail-item__index {
    background: #3b82f6;
    color: #fff;
  }
}

.item-batch-bar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 12px;
  height: 0;
  overflow: hidden;
  transition: height 0.2s, padding 0.2s;
  background: #f9fafb;
  border-top: 1px solid transparent;

  &--active {
    height: 40px;
    padding: 8px 12px;
    border-top-color: $border;
  }

  &__info {
    font-size: 12px;
    color: $text-light;
  }

  &__actions {
    display: flex;
    gap: 8px;
  }
}

.mini-stat {
  text-align: center;
  padding: 4px 6px;
  border-radius: 4px;

  &__label {
    font-size: 10px;
    display: block;
    color: #6b7280;
    margin-bottom: 2px;
  }

  &__value {
    font-weight: 600;
    font-size: 13px;
    display: block;
  }

  &__delta {
    font-size: 10px;
    display: block;
  }

  &--want {
    background: #fef2f2;
    .mini-stat__value,
    .mini-stat__delta { color: #ef4444; }
  }
  &--view {
    background: #ecfdf5;
    .mini-stat__value,
    .mini-stat__delta { color: #10b981; }
  }
  &--rate {
    background: #f5f3ff;
    .mini-stat__value { color: #8b5cf6; }
  }
}

.detail-chart {
  &__head {
    padding: 10px 16px;
    border-bottom: 1px solid $border;
    background: #fff;
  }
  &__item-bar {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 12px;
    padding-bottom: 10px;
    margin-bottom: 10px;
    border-bottom: 1px dashed $border;
  }

  &__item-title {
    flex: 1;
    min-width: 0;
    font-size: 13px;
    font-weight: 600;
    color: $text;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }

  &__item-actions {
    display: flex;
    gap: 6px;
    flex-shrink: 0;
  }








  &__title-row {
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    gap: 12px;
  }

  &__body {
    flex: 1;
    min-height: 0;
    padding: 16px;
    display: flex;
    flex-direction: column;
    gap: 12px;
    overflow-y: auto;
  }

  &--empty {
    align-items: center;
    justify-content: center;
    color: $text-muted;
    font-size: 13px;
    padding: 40px;
  }
}

.chart-controls-left,
.chart-controls-right {
  display: flex;
  align-items: center;
  gap: 8px;
}

.ctrl-label {
  font-size: 12px;
  color: $text-muted;
}

.seg-btn {
  height: 28px;
  padding: 0 12px;
  font-size: 12px;
  border-radius: 6px;
  border: 1px solid $border;
  background: #fff;
  color: $text-light;
  cursor: pointer;
  transition: all 0.2s;

  &:hover {
    border-color: #d1d5db;
  }

  &.active {
    background: #3b82f6;
    color: #fff;
    border-color: #3b82f6;
  }
}

.charts-wrapper {
  display: grid;
  grid-template-columns: 1fr;
  gap: 16px;
}

.single-chart {
  background: #fff;
  border: 1px solid #e5e7eb;
  border-radius: 8px;
  overflow: hidden;
  display: flex;
  flex-direction: column;
}

.chart-header {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 16px 20px;
  background: #f9fafb;
  border-bottom: 1px solid #e5e7eb;
}

.chart-dot {
  width: 12px;
  height: 12px;
  border-radius: 50%;

  &--want {
    background: #ef4444;
  }

  &--view {
    background: #06b6d4;
  }
}

.chart-title {
  font-size: 16px;
  font-weight: 600;
  color: $text;
}

.chart-container {
  padding: 12px;
  min-height: 0;
  flex: 1;
}

.custom-chart {
  width: 100%;
  height: auto;
}

.chart-empty {
  text-align: center;
  font-size: 12px;
  color: $text-muted;
  padding: 40px 0;
}

@media (max-width: 1280px) {
  .stats-grid {
    grid-template-columns: repeat(2, 1fr);
  }
  .shop-table__head,
  .shop-table__row {
    grid-template-columns: 40px 46px minmax(180px, 2fr) 110px 80px 80px 90px 110px 110px 130px 100px 110px;
    font-size: 12px;
  }
  .filter-bar {
    grid-template-columns: 1fr 1fr;
  }
}

@media (max-width: 768px) {
  .detail-chart__title-row {
    flex-direction: column;
    align-items: flex-start;
  }
  
  .custom-chart {
    max-width: 100%;
    overflow-x: auto;
  }
}

/* ===== 暗黑模式全面适配 ===== */
html.dark .page-hero { background: linear-gradient(135deg, #0f2640 0%, #1a4f9e 100%); }

html.dark .stat-card {
  background: var(--app-surface);
  color: var(--text-primary);
}
html.dark .stat-card__value { color: var(--text-primary); }
html.dark .stat-card__label { color: var(--text-secondary); }

html.dark .shop-table {
  background: var(--app-surface);
  border-color: var(--app-border);
}
html.dark .shop-table__head {
  background: var(--app-surface-hover);
  color: var(--text-secondary);
  border-color: var(--app-border);
}
html.dark .shop-table__row {
  border-color: var(--app-border);
}
html.dark .shop-table__row:hover { background: var(--app-surface-hover); }
html.dark .shop-meta__name { color: var(--text-primary); }
html.dark .shop-meta__link { color: var(--text-secondary); }
html.dark .num-text { color: var(--text-primary); }
html.dark .time-text { color: var(--text-secondary); }
html.dark .filter-bar { background: transparent; }

html.dark .detail-drawer { background: var(--app-bg); }
html.dark .detail-drawer__title { color: var(--text-primary); }
html.dark .detail-drawer__meta { color: var(--text-secondary); }

html.dark .detail-cards .detail-stat {
  background: var(--app-surface);
  color: var(--text-primary);
}
html.dark .detail-stat__label { color: var(--text-secondary); }
html.dark .detail-stat__delta--neg { color: var(--danger) !important; }

html.dark .detail-list { border-color: var(--app-border); }
html.dark .detail-list__head { background: var(--app-surface-hover); border-color: var(--app-border); }
html.dark .detail-list__title { color: var(--text-primary); }
html.dark .detail-item {
  border-color: var(--app-border);
  color: var(--text-primary);
}
html.dark .detail-item:hover { background: var(--app-surface-hover); }
html.dark .detail-item.active { background: var(--primary-soft); }

html.dark .mini-stat__label { color: var(--text-secondary); }
html.dark .mini-stat__value { color: var(--text-primary); }
html.dark .mini-stat--want { background: var(--danger-soft); }
html.dark .mini-stat--want .mini-stat__delta,
html.dark .mini-stat--want .mini-stat__value { color: var(--warning); }
html.dark .mini-stat--view { background: var(--success-soft); }
html.dark .mini-stat--view .mini-stat__delta,
html.dark .mini-stat--view .mini-stat__value { color: var(--success); }
html.dark .mini-stat--rate { background: var(--primary-soft); }
html.dark .mini-stat--rate .mini-stat__value { color: var(--primary); }

html.dark .detail-chart__head { background: var(--app-surface); border-color: var(--app-border); }
html.dark .detail-chart__item-title { color: var(--text-primary); }
html.dark .seg-btn {
  background: var(--app-surface);
  border-color: var(--app-border);
  color: var(--text-secondary);
}
html.dark .seg-btn:hover { border-color: var(--app-border); background: var(--app-surface-hover); }
html.dark .seg-btn.active { background: var(--primary); color: #fff; border-color: var(--primary); }
html.dark .ctrl-label { color: var(--text-secondary); }

html.dark .single-chart { background: var(--app-surface); border-color: var(--app-border); }
html.dark .chart-header { background: var(--app-surface-hover); border-color: var(--app-border); }
html.dark .chart-title { color: var(--text-primary); }
html.dark .chart-container svg text { fill: var(--text-secondary); }
html.dark .chart-empty { color: var(--text-muted); }

/* ===== 采集设置 Drawer ===== */
.settings-drawer {
  display: flex;
  flex-direction: column;
  height: 100%;
}

.settings-section {
  &__title {
    font-size: 15px;
    font-weight: 600;
    color: $text;
    margin: 0 0 4px;
  }

  &__desc {
    font-size: 12px;
    color: $text-muted;
    margin: 0 0 16px;
  }

  &__head {
    display: flex;
    align-items: center;
    justify-content: space-between;
    margin-bottom: 12px;
  }
}

.settings-default-row {
  display: flex;
  align-items: center;
  gap: 12px;
}

.settings-label {
  font-size: 13px;
  font-weight: 500;
  color: $text;
  white-space: nowrap;
}

.settings-hint {
  font-size: 12px;
  color: $text-muted;
}

.settings-shop-table {
  border: 1px solid $border;
  border-radius: 8px;
  overflow: hidden;

  &__head,
  &__row {
    display: grid;
    grid-template-columns: 1fr 80px 100px 100px;
    gap: 8px;
    padding: 10px 14px;
    align-items: center;
  }

  &__head {
    background: #f9fafb;
    border-bottom: 1px solid $border;
    font-size: 12px;
    color: $text-light;
    font-weight: 500;
  }

  &__row {
    border-bottom: 1px solid #f3f4f6;
    font-size: 13px;
    color: $text;

    &:last-child { border-bottom: none; }
    &:hover { background: #fafbfc; }
  }

  &__empty {
    padding: 40px 0;
    text-align: center;
    color: $text-muted;
    font-size: 13px;
  }
}

.s-col {
  min-width: 0;

  &--name {
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
    font-weight: 500;
  }

  &--count {
    text-align: center;
    color: $text-light;
  }

  &--limit {
    text-align: center;
  }

  &--action {
    text-align: right;
  }
}

.s-limit-text {
  font-size: 13px;
  font-weight: 500;
  color: $text-muted;

  &--custom {
    color: $text;
    font-weight: 600;

    &::after {
      content: '*';
      color: $accent;
      margin-left: 2px;
    }
  }
}

.settings-footer {
  display: flex;
  justify-content: flex-end;
  gap: 8px;
  padding-top: 20px;
  margin-top: auto;
}

html.dark .section { background: transparent; }
html.dark .section__title { color: var(--text-primary); }
html.dark .section__update { color: var(--text-muted); }

html.dark .row-btn { color: var(--text-secondary); }
html.dark .row-btn:hover { color: var(--primary); }
html.dark .row-btn--danger:hover { color: var(--danger); border-color: var(--danger); background: var(--danger-soft); }

html.dark .settings-section__title { color: var(--text-primary); }
html.dark .settings-section__desc { color: var(--text-muted); }
html.dark .settings-label { color: var(--text-primary); }
html.dark .settings-hint { color: var(--text-muted); }
html.dark .settings-shop-table { border-color: var(--app-border); }
html.dark .settings-shop-table__head { background: var(--app-surface-hover); border-color: var(--app-border); color: var(--text-secondary); }
html.dark .settings-shop-table__row { border-color: var(--app-border); color: var(--text-primary); }
html.dark .settings-shop-table__row:hover { background: var(--app-surface-hover); }
html.dark .settings-shop-table__empty { color: var(--text-muted); }
html.dark .s-col--count { color: var(--text-secondary); }
html.dark .s-limit-text { color: var(--text-muted); }
html.dark .s-limit-text--custom { color: var(--text-primary); }
html.dark .tool-btn { color: var(--text-secondary); border-color: var(--app-border); }
html.dark .tool-btn:hover { background: var(--app-surface-hover); }

html.dark .status-pill { background: var(--app-surface-hover); color: var(--text-secondary); }
html.dark .status-pill--success { color: var(--success); }
html.dark .status-pill--warn { color: var(--warning); }
html.dark .status-pill--danger { color: var(--danger); }

html.dark .group-select .el-select__wrapper { background: var(--app-surface); }
</style>
