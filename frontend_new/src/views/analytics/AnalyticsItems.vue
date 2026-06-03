<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { CopyDocument, Delete, Download, Edit, Plus, Refresh, Search } from '@element-plus/icons-vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { fetchItemAnalytics, fetchItemHistory, updateItem, deleteItem, batchDeleteItems } from '@/api/analytics-items'
import type { GroupConfig, ItemAnalyticsRow, ItemHistory } from '@/api/types'
import { fetchItemGroups } from '@/api/item-groups'
import { batchCreateItemLinks } from '@/api/collect'
import PageHeader from '@/components/common/PageHeader.vue'
import TrendChart from '@/components/common/TrendChart.vue'
import CollectQueue from '@/components/common/CollectQueue.vue'
import ItemHistoryTable from '@/components/shop/ItemHistoryTable.vue'
import ItemGroupManager from '@/components/shop/ItemGroupManager.vue'
import { deltaClass, formatDelta, formatNumber } from '@/utils/format'
import { cleanGoofishLink, batchCleanGoofishLinks } from '@/utils/link'

const rows = ref<ItemAnalyticsRow[]>([])
const loading = ref(false)
const sort = ref<'wantDelta' | 'viewDelta' | 'inquiryRate' | 'wantCount' | 'viewCount'>('wantDelta')
const keyword = ref('')
const collectStatus = ref<'never' | 'old' | 'this' | ''>('')
const groupConfig = ref<GroupConfig>({ groups: [], assignments: {} })
const groupFilter = ref<string>('')
const monitorDaysFilter = ref<string>('')
const monitorDaysCustom = ref<string>('')
const groupManagerVisible = ref(false)
const addDialogVisible = ref(false)
const addInput = ref('')
const addLoading = ref(false)
const addGroupId = ref<string>('')
const editDialog = ref({ visible: false, itemId: '', url: '', note: '', loading: false })
const editFormRef = ref()

const historyCache = ref<Record<string, ItemHistory>>({})
const historyLoading = ref<Record<string, boolean>>({})
const expandedTabs = ref<Record<string, 'chart' | 'history'>>({})

const queueItems = ref<ItemAnalyticsRow[]>([])
const collectQueue = ref<InstanceType<typeof CollectQueue> | null>(null)
const selectedItems = ref<ItemAnalyticsRow[]>([])
const tableRef = ref<{ clearSelection: () => void } | null>(null)

watch([collectStatus, groupFilter, monitorDaysFilter], () => {
  selectedItems.value = []
  tableRef.value?.clearSelection()
})

async function load() {
  loading.value = true
  try {
    const data = await fetchItemAnalytics({
      sort: sort.value,
      keyword: keyword.value || undefined,
      limit: 100,
    })
    rows.value = data.items
    historyCache.value = {}
  } finally {
    loading.value = false
  }
}

const filteredRows = computed(() => {
  let list = rows.value
  if (collectStatus.value === 'never')
    list = list.filter((r) => !r.lastUpdated)
  else if (collectStatus.value === 'old')
    list = list.filter((r) => !!r.lastUpdated)
  else if (collectStatus.value === 'this')
    list = list.filter((r) => r.isCurrentBatch)
  if (groupFilter.value) {
    const filterVal = parseInt(groupFilter.value)
    if (!isNaN(filterVal)) {
      list = list.filter((r) => r.groupId === filterVal)
    }
  }

  // 监控天数筛选
  if (monitorDaysFilter.value) {
    if (monitorDaysFilter.value === 'custom') {
      // 自定义范围
      const customValue = monitorDaysCustom.value.trim()
      if (customValue) {
        list = list.filter((r) => matchMonitorDaysCustom(r.monitorDays, customValue))
      }
    } else {
      // 精准匹配：第0天、第1天...第7天
      const targetDay = parseInt(monitorDaysFilter.value)
      if (!isNaN(targetDay)) {
        list = list.filter((r) => r.monitorDays === targetDay)
      }
    }
  }

  return list
})

function matchMonitorDaysCustom(days: number | undefined, input: string): boolean {
  if (days === undefined) return false
  // 支持格式：>7, >=7, <7, <=7, 3-8, 10
  input = input.trim()

  // 范围：3-8
  if (input.includes('-')) {
    const parts = input.split('-').map(s => parseInt(s.trim()))
    if (parts.length === 2 && !isNaN(parts[0]) && !isNaN(parts[1])) {
      return days >= parts[0] && days <= parts[1]
    }
    return false
  }

  // 大于等于：>=7
  if (input.startsWith('>=')) {
    const val = parseInt(input.slice(2).trim())
    return !isNaN(val) && days >= val
  }

  // 大于：>7
  if (input.startsWith('>')) {
    const val = parseInt(input.slice(1).trim())
    return !isNaN(val) && days > val
  }

  // 小于等于：<=7
  if (input.startsWith('<=')) {
    const val = parseInt(input.slice(2).trim())
    return !isNaN(val) && days <= val
  }

  // 小于：<7
  if (input.startsWith('<')) {
    const val = parseInt(input.slice(1).trim())
    return !isNaN(val) && days < val
  }

  // 精准匹配：10
  const val = parseInt(input)
  if (!isNaN(val)) {
    return days === val
  }

  // 无法识别，静默处理
  return true
}

async function ensureHistory(itemId: string) {
  if (historyCache.value[itemId] || historyLoading.value[itemId]) return
  historyLoading.value[itemId] = true
  try {
    historyCache.value[itemId] = await fetchItemHistory(itemId)
  } finally {
    historyLoading.value[itemId] = false
  }
}

function onExpand(row: ItemAnalyticsRow) {
  if (!expandedTabs.value[row.itemId]) expandedTabs.value[row.itemId] = 'history'
  ensureHistory(row.itemId)
}

function addToQueue(row: ItemAnalyticsRow) {
  if (queueItems.value.some((i) => i.itemId === row.itemId)) return
  queueItems.value.push(row)
}

function handleSelectionChange(selection: ItemAnalyticsRow[]) {
  selectedItems.value = selection
}

function addBatchToQueue() {
  const targets = selectedItems.value.length > 0 ? selectedItems.value : filteredRows.value
  for (const row of targets) {
    if (!queueItems.value.some((i) => i.itemId === row.itemId))
      queueItems.value.push(row)
  }
}

function removeFromQueue(itemId: string) {
  queueItems.value = queueItems.value.filter((i) => i.itemId !== itemId)
}

function clearQueue() {
  queueItems.value = []
}

async function onCollectComplete(itemIds: string[]) {
  await load()
  collectStatus.value = 'this'
  const map = new Map(rows.value.map((r) => [r.itemId, r]))
  collectQueue.value?.applyAfterData(map)
}

function openEdit(row: ItemAnalyticsRow) {
  editDialog.value = { visible: true, itemId: row.itemId, url: row.itemUrl, note: row.note || '', loading: false }
}

async function submitEdit() {
  const { itemId, url, note } = editDialog.value

  // 清洗链接
  const cleanResult = await cleanGoofishLink(url)
  if (!cleanResult.success) {
    ElMessage.error(cleanResult.error || '链接格式不正确')
    return
  }

  editDialog.value.loading = true
  try {
    await updateItem(itemId, { url: cleanResult.cleanedUrl, note })
    editDialog.value.visible = false
    ElMessage({ message: '保存成功', type: 'success', duration: 2000 })
    await load()
  } catch (e) {
    ElMessage({ message: '保存失败', type: 'error', duration: 3000 })
  } finally {
    editDialog.value.loading = false
  }
}

async function confirmDelete(row: ItemAnalyticsRow) {
  try {
    await ElMessageBox.confirm(
      `确定要删除「${row.title}」吗？删除后将无法恢复该商品的所有历史数据。`,
      '确认删除',
      {
        type: 'warning',
        confirmButtonText: '确定删除',
        cancelButtonText: '取消',
        confirmButtonClass: 'el-button--danger',
      }
    )
    await deleteItem(row.itemId)
    ElMessage({ message: '删除成功', type: 'success', duration: 2000 })
    await load()
  } catch (e) {
    if (e !== 'cancel') {
      ElMessage({ message: '删除失败', type: 'error', duration: 3000 })
    }
  }
}

async function batchDelete() {
  if (selectedItems.value.length === 0) return

  try {
    await ElMessageBox.confirm(
      `确定要删除选中的 ${selectedItems.value.length} 件商品吗？删除后将无法恢复这些商品的所有历史数据。`,
      '确认批量删除',
      {
        type: 'warning',
        confirmButtonText: '确定删除',
        cancelButtonText: '取消',
        confirmButtonClass: 'el-button--danger',
      }
    )

    const itemIds = selectedItems.value.map(item => item.itemId)
    const result = await batchDeleteItems(itemIds)

    if (result.deleted > 0) {
      ElMessage({
        message: `成功删除 ${result.deleted} 件商品${result.failed > 0 ? `，失败 ${result.failed} 件` : ''}`,
        type: 'success',
        duration: 3000
      })
    } else {
      ElMessage({ message: '删除失败', type: 'error', duration: 3000 })
    }

    selectedItems.value = []
    tableRef.value?.clearSelection()
    await load()
  } catch (e) {
    if (e !== 'cancel') {
      ElMessage({ message: '批量删除失败', type: 'error', duration: 3000 })
    }
  }
}

function copyLink(url: string) {
  if (!url) {
    ElMessage({ message: '链接为空', type: 'warning', duration: 2000 })
    return
  }

  navigator.clipboard.writeText(url).then(() => {
    ElMessage({ message: '链接已复制到剪贴板', type: 'success', duration: 2000 })
  }).catch(() => {
    ElMessage({ message: '复制失败', type: 'error', duration: 2000 })
  })
}

async function onGroupChange(row: ItemAnalyticsRow, val: string | number) {
  const groupId = val ? parseInt(String(val)) : null
  if (groupId && isNaN(groupId)) return
  try {
    await updateItem(row.itemId, { group_id: groupId })
    row.groupId = groupId
    const group = groupConfig.value.groups.find((g) => parseInt(g.id) === groupId)
    row.groupName = group ? group.name : ''
    ElMessage.success('分组已更新')
  } catch {
    ElMessage.error('分组更新失败')
  }
}

function copySelectedLinks() {
  if (selectedItems.value.length === 0) return

  const links = selectedItems.value
    .map(item => item.itemUrl)
    .filter(Boolean)
    .join('\n')

  if (!links) {
    ElMessage({ message: '没有可复制的链接', type: 'warning', duration: 2000 })
    return
  }

  navigator.clipboard.writeText(links).then(() => {
    ElMessage({
      message: `已复制 ${selectedItems.value.length} 个商品链接到剪贴板`,
      type: 'success',
      duration: 2000
    })
  }).catch(() => {
    ElMessage({ message: '复制失败', type: 'error', duration: 2000 })
  })
}

function exportCsv() {
  const header = ['店铺', '商品', 'URL', '想要', '浏览', '想要增量', '浏览增量', '询问率']
  const lines = [header.join(',')]
  for (const r of filteredRows.value) {
    lines.push(
      [
        r.shopName,
        `"${r.title.replace(/"/g, '""')}"`,
        r.itemUrl,
        r.wantCount,
        r.viewCount,
        r.wantDelta,
        r.viewDelta,
        r.inquiryRate != null ? (r.inquiryRate * 100).toFixed(2) + '%' : '-',
      ].join(','),
    )
  }
  const blob = new Blob(['﻿' + lines.join('\n')], { type: 'text/csv;charset=utf-8' })
  const a = document.createElement('a')
  a.href = URL.createObjectURL(blob)
  a.download = `goofish-items-${new Date().toISOString().slice(0, 10)}.csv`
  a.click()
  URL.revokeObjectURL(a.href)
}

async function submitAddItems() {
  const urls = addInput.value.split('\n').map((s) => s.trim()).filter(Boolean)
  if (!urls.length) return

  // 清洗所有链接
  const cleanResults = await batchCleanGoofishLinks(urls)
  const cleanedUrls: string[] = []
  const errors: string[] = []

  cleanResults.forEach((result, index) => {
    if (result.success && result.cleanedUrl) {
      cleanedUrls.push(result.cleanedUrl)
    } else {
      errors.push(`第 ${index + 1} 行: ${result.error}`)
    }
  })

  // 如果有错误，显示错误信息
  if (errors.length > 0) {
    ElMessage.error({
      message: `以下链接格式不正确：\n${errors.slice(0, 5).join('\n')}${errors.length > 5 ? `\n...还有 ${errors.length - 5} 个错误` : ''}`,
      duration: 5000,
      dangerouslyUseHTMLString: false,
    })
    return
  }

  if (!cleanedUrls.length) {
    ElMessage.warning('没有有效的链接')
    return
  }

  addLoading.value = true
  try {
    const res = await batchCreateItemLinks(cleanedUrls, addGroupId.value ? parseInt(addGroupId.value) : null)
    ElMessage.success(`已添加 ${res.inserted} 件，跳过 ${res.skipped} 件`)
    addDialogVisible.value = false
    addInput.value = ''
    addGroupId.value = ''
    await load()
    if (res.inserted > 0) collectStatus.value = 'never'
  } finally {
    addLoading.value = false
  }
}

function formatMonitorDays(days: number | undefined): string {
  if (days === undefined || days === null) return '第0天'
  return `第${days}天`
}

function formatFirstCollectedDate(dateStr: string): string {
  if (!dateStr) return ''
  try {
    const dt = new Date(dateStr)
    return dt.toLocaleDateString('zh-CN', { year: 'numeric', month: '2-digit', day: '2-digit' })
  } catch {
    return dateStr
  }
}

onMounted(() => {
  load()
  fetchItemGroups().then((d) => { groupConfig.value = d })
  document.addEventListener('analytics-items:refresh', load)
})
onBeforeUnmount(() => {
  document.removeEventListener('analytics-items:refresh', load)
})
defineExpose({ refresh: load })
</script>

<template>
  <div class="analytics-items">
    <PageHeader title="商品分析" description="跨店铺查看商品维度的排行与趋势">
      <template #actions>
        <ElInput
          v-model="keyword"
          :prefix-icon="Search"
          placeholder="搜索商品标题 / 店铺"
          clearable
          style="width: 260px"
          @change="load"
        />
        <ElButton :icon="Plus" @click="addDialogVisible = true">添加商品</ElButton>
        <ElButton :icon="Download" plain @click="exportCsv">导出 CSV</ElButton>
        <ElButton :icon="Refresh" :loading="loading" @click="load">刷新</ElButton>
      </template>
    </PageHeader>

    <ElDialog v-model="addDialogVisible" title="添加商品链接" width="480px">
      <ElInput
        v-model="addInput"
        type="textarea"
        :rows="6"
        placeholder="每行一个链接，支持批量粘贴"
      />
      <div style="margin: 12px 0;">
        <ElSelect v-model="addGroupId" placeholder="选择所属分组（可选）" clearable style="width:100%;">
          <ElOption v-for="g in groupConfig.groups" :key="g.id" :label="g.name" :value="g.id" />
        </ElSelect>
      </div>
      <template #footer>
        <ElButton @click="addDialogVisible = false">取消</ElButton>
        <ElButton type="primary" :loading="addLoading" @click="submitAddItems">添加</ElButton>
      </template>
    </ElDialog>

    <ElCard shadow="never" class="analytics-items__card">
      <div class="analytics-items__filters">
        <ElSelect v-model="monitorDaysFilter" placeholder="监控天数" clearable style="width: 140px">
          <ElOption value="0" label="第0天（未采集）" />
          <ElOption value="1" label="第1天" />
          <ElOption value="2" label="第2天" />
          <ElOption value="3" label="第3天" />
          <ElOption value="4" label="第4天" />
          <ElOption value="5" label="第5天" />
          <ElOption value="6" label="第6天" />
          <ElOption value="7" label="第7天" />
          <ElOption value="custom" label="自定义范围" />
        </ElSelect>
        <ElInput
          v-if="monitorDaysFilter === 'custom'"
          v-model="monitorDaysCustom"
          placeholder="如: >7 或 3-8"
          clearable
          style="width: 160px"
          @blur="() => {}"
          @keyup.enter="() => {}"
        />
        <ElSelect v-model="collectStatus" placeholder="采集状态" clearable style="width: 120px">
          <ElOption value="this" label="本次采集" />
          <ElOption value="old" label="已采集" />
          <ElOption value="never" label="未采集" />
        </ElSelect>
        <ElSelect v-model="groupFilter" placeholder="上架店铺" clearable style="width: 110px">
          <ElOption v-for="g in groupConfig.groups" :key="g.id" :label="g.name" :value="String(g.id)" />
        </ElSelect>
        <ElButton @click="groupManagerVisible = true">分组管理</ElButton>
        <ElButton
          type="primary"
          :disabled="filteredRows.length === 0"
          @click="addBatchToQueue"
        >
          {{ selectedItems.length > 0 ? `采集选中 (${selectedItems.length}件)` : `采集全部 (${filteredRows.length}件)` }}
        </ElButton>
        <ElButton
          :icon="CopyDocument"
          :disabled="selectedItems.length === 0"
          @click="copySelectedLinks"
        >
          复制链接 ({{ selectedItems.length }})
        </ElButton>
        <ElButton
          type="danger"
          :icon="Delete"
          :disabled="selectedItems.length === 0"
          @click="batchDelete"
        >
          批量删除 ({{ selectedItems.length }})
        </ElButton>
        <ElSelect v-model="sort" style="width: 160px" @change="load">
          <ElOption value="wantDelta" label="按想要增量" />
          <ElOption value="viewDelta" label="按浏览增量" />
          <ElOption value="wantCount" label="按想要总数" />
          <ElOption value="viewCount" label="按浏览总数" />
          <ElOption value="inquiryRate" label="按询单率" />
        </ElSelect>
      </div>

      <ElTable
        ref="tableRef"
        v-loading="loading"
        :data="filteredRows"
        stripe
        border
        style="width: 100%"
        @expand-change="(row: ItemAnalyticsRow) => onExpand(row)"
        @selection-change="handleSelectionChange"
      >
        <ElTableColumn type="selection" width="48" />
        <ElTableColumn type="expand">
          <template #default="{ row }">
            <div v-loading="historyLoading[row.itemId]" class="analytics-items__expand">
              <template v-if="historyCache[row.itemId]">
                <ElTabs v-model="expandedTabs[row.itemId]" size="small">
                  <ElTabPane label="历史记录" name="history">
                    <ItemHistoryTable :records="historyCache[row.itemId].records" />
                  </ElTabPane>
                  <ElTabPane label="趋势图" name="chart">
                    <TrendChart :records="[...historyCache[row.itemId].records].reverse()" height="220px" />
                  </ElTabPane>
                </ElTabs>
              </template>
              <ElEmpty v-else description="暂无历史数据" :image-size="80" />
            </div>
          </template>
        </ElTableColumn>
        <ElTableColumn label="排名" type="index" width="64" />
        <ElTableColumn prop="title" label="商品" min-width="280" show-overflow-tooltip>
          <template #default="{ row }">
            <ElLink :href="row.itemUrl" target="_blank" type="primary">
              {{ row.title || row.itemUrl }}
            </ElLink>
          </template>
        </ElTableColumn>
        <ElTableColumn label="监控天数" width="110">
          <template #default="{ row }">
            <ElTooltip
              v-if="row.firstCollectedAt"
              :content="`首次采集: ${formatFirstCollectedDate(row.firstCollectedAt)}`"
              placement="top"
            >
              <span>{{ formatMonitorDays(row.monitorDays) }}</span>
            </ElTooltip>
            <span v-else>{{ formatMonitorDays(row.monitorDays) }}</span>
          </template>
        </ElTableColumn>
        <ElTableColumn prop="wantCount" label="想要" width="130" sortable>
          <template #default="{ row }">
            {{ formatNumber(row.wantCount) }}
            <span class="delta-arrow">→</span>
            <span :class="deltaClass(row.wantDelta)">{{ formatDelta(row.wantDelta) }}</span>
          </template>
        </ElTableColumn>
        <ElTableColumn prop="viewCount" label="浏览" width="130" sortable>
          <template #default="{ row }">
            {{ formatNumber(row.viewCount) }}
            <span class="delta-arrow">→</span>
            <span :class="deltaClass(row.viewDelta)">{{ formatDelta(row.viewDelta) }}</span>
          </template>
        </ElTableColumn>
        <ElTableColumn prop="inquiryRate" label="询单率" width="160" sortable>
          <template #default="{ row }">
            {{ row.inquiryRate != null ? (row.inquiryRate * 100).toFixed(2) + '%' : '-' }}
            <span class="delta-arrow">→</span>
            <span v-if="row.inquiryRateDelta != null" :class="deltaClass(row.inquiryRateDelta)">
              {{ row.inquiryRateDelta > 0 ? '+' : '' }}{{ (row.inquiryRateDelta * 100).toFixed(2) }}%
            </span>
            <span v-else class="flat">-</span>
          </template>
        </ElTableColumn>
        <ElTableColumn label="分组" width="120">
          <template #default="{ row }">
            <ElSelect
              :model-value="row.groupId ? String(row.groupId) : ''"
              placeholder="未分组"
              size="small"
              clearable
              style="width:100px;"
              @update:model-value="(val: any) => onGroupChange(row, val)"
            >
              <ElOption v-for="g in groupConfig.groups" :key="g.id" :label="g.name" :value="g.id" />
            </ElSelect>
          </template>
        </ElTableColumn>
        <ElTableColumn label="备注" width="150" show-overflow-tooltip>
          <template #default="{ row }">
            <span style="color: var(--el-text-color-secondary)">{{ row.note || '—' }}</span>
          </template>
        </ElTableColumn>

        <ElTableColumn label="操作" width="240" fixed="right">
          <template #default="{ row }">
            <ElButton link type="primary" :icon="Plus" @click="addToQueue(row)">采集</ElButton>
            <ElButton link :icon="CopyDocument" @click="copyLink(row.itemUrl)">复制</ElButton>
            <ElButton link :icon="Edit" @click="openEdit(row)">编辑</ElButton>
            <ElButton link type="danger" :icon="Delete" @click="confirmDelete(row)">删除</ElButton>
          </template>
        </ElTableColumn>
      </ElTable>
    </ElCard>

    <CollectQueue
      ref="collectQueue"
      :items="queueItems"
      @remove="removeFromQueue"
      @clear="clearQueue"
      @collect-complete="onCollectComplete"
    />
    <ItemGroupManager
      v-model="groupManagerVisible"
      :items="rows"
      @saved="(d) => { groupConfig = d; load() }"
    />
    <ElDialog
      v-model="editDialog.visible"
      title="编辑商品"
      width="500px"
      :close-on-click-modal="false"
    >
      <ElForm ref="editFormRef" :model="editDialog" label-width="80px">
        <ElFormItem
          label="商品链接"
          prop="url"
          :rules="[{ required: true, message: '请输入商品链接', trigger: 'blur' }]"
        >
          <ElInput
            v-model="editDialog.url"
            placeholder="请输入闲鱼商品链接"
            clearable
          />
        </ElFormItem>
        <ElFormItem label="备注说明">
          <ElInput
            v-model="editDialog.note"
            type="textarea"
            :rows="4"
            placeholder="可选：添加备注信息"
            maxlength="200"
            show-word-limit
          />
        </ElFormItem>
      </ElForm>
      <template #footer>
        <ElButton @click="editDialog.visible = false">取消</ElButton>
        <ElButton type="primary" :loading="editDialog.loading" @click="submitEdit">保存</ElButton>
      </template>
    </ElDialog>
  </div>
</template>

<style lang="scss" scoped>
.analytics-items {
  &__filters {
    display: flex;
    gap: 12px;
    align-items: center;
    margin-bottom: 16px;
    flex-wrap: wrap;
  }

  &__expand {
    padding: 12px 24px;
    background: var(--app-bg);
  }
}

.delta-arrow {
  margin: 0 4px;
  font-size: 12px;
  color: var(--el-text-color-secondary);
}

.delta {
  margin-left: 4px;
  font-size: 12px;

  &.up { color: var(--el-color-success); }
  &.down { color: var(--el-color-danger); }
  &.flat { color: var(--el-text-color-secondary); }
}

.up, .down, .flat {
  font-size: 12px;
}

.up { color: var(--el-color-success); }
.down { color: var(--el-color-danger); }
.flat { color: var(--el-text-color-secondary); }

.delta-neutral {
  font-size: 12px;
  color: var(--el-text-color-secondary);
}


</style>
