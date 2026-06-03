import { defineStore } from 'pinia'
import { ref } from 'vue'
import { ElMessage } from 'element-plus'
import {
  createItemLink,
  createShopLink,
  deleteItemLink,
  deleteShopLink,
  getCollectTask,
  importShopsExcel as importShopsExcelApi,
  listItemLinks,
  listShopLinks,
  runBatchShopCollect,
  runItemCollect,
  runShopCollect,
  updateItemLink,
  updateShopLink,
} from '@/api/collect'
import type { CollectStatus, CollectTask, ItemLink, ShopLink } from '@/api/types'
import { useAnalysisStore } from '@/stores/analysis'

interface RunningTask {
  taskId: string
  linkId: string
  kind: 'shop' | 'item'
  status: CollectStatus
  progress: number
  message?: string
  timer?: ReturnType<typeof setInterval>
}

const POLL_INTERVAL_MS = 1500

export const useCollectStore = defineStore('collect', () => {
  const shopLinks = ref<ShopLink[]>([])
  const itemLinks = ref<ItemLink[]>([])
  const loadingShops = ref(false)
  const loadingItems = ref(false)
  const runningTasks = ref<Record<string, RunningTask>>({})

  function _setLinkStatus(kind: 'shop' | 'item', id: string, status: CollectStatus) {
    const list = kind === 'shop' ? shopLinks.value : itemLinks.value
    const link = list.find((x) => x.id === id)
    if (link) link.lastStatus = status
  }

  function _stopPolling(linkId: string) {
    const t = runningTasks.value[linkId]
    if (t?.timer) clearInterval(t.timer)
    delete runningTasks.value[linkId]
  }

  function _startPolling(kind: 'shop' | 'item', linkId: string, task: CollectTask) {
    if (runningTasks.value[linkId]?.timer) clearInterval(runningTasks.value[linkId].timer)
    const entry: RunningTask = {
      taskId: task.taskId,
      linkId,
      kind,
      status: task.status,
      progress: task.progress ?? 0,
      message: task.message,
    }
    entry.timer = setInterval(async () => {
      try {
        const t = await getCollectTask(entry.taskId)
        entry.status = t.status
        entry.progress = t.progress ?? entry.progress
        entry.message = t.message
        runningTasks.value = { ...runningTasks.value, [linkId]: { ...entry } }
        if (t.status === 'success' || t.status === 'failed') {
          _stopPolling(linkId)
          _setLinkStatus(kind, linkId, t.status)
          if (t.status === 'success') {
            ElMessage.success(`采集完成: ${linkId}`)
            // A1 兜底：让分析页下次进入时拉到新数据（worker 已通过 HTTP 清后端缓存，
            // 这里再让前端 store 主动 reload，覆盖 worker 调失败 / 其它场景）
            if (kind === 'shop') {
              try {
                const analysisStore = useAnalysisStore()
                analysisStore.collectStatusFilter = 'current'
                await analysisStore.load(true)
              } catch {
                /* 容错：不影响采集状态 */
              }
            }
          } else {
            ElMessage.error(`采集失败: ${t.message || linkId}`)
          }
          if (kind === 'shop') await loadShops()
          else await loadItems()
        }
      } catch {
        _stopPolling(linkId)
      }
    }, POLL_INTERVAL_MS)
    runningTasks.value = { ...runningTasks.value, [linkId]: entry }
  }

  async function loadShops() {
    loadingShops.value = true
    try {
      shopLinks.value = (await listShopLinks()).items
    } finally {
      loadingShops.value = false
    }
  }

  async function addShop(data: { url: string; note?: string }) {
    const link = await createShopLink(data)
    shopLinks.value.unshift(link)
    ElMessage.success('已添加')
  }

  async function editShop(id: string, data: { url?: string; note?: string }) {
    const updated = await updateShopLink(id, data)
    const i = shopLinks.value.findIndex((x) => x.id === id)
    if (i >= 0) shopLinks.value[i] = updated
    ElMessage.success('已更新')
  }

  async function removeShop(id: string) {
    await deleteShopLink(id)
    shopLinks.value = shopLinks.value.filter((x) => x.id !== id)
    _stopPolling(id)
    ElMessage.success('已删除')
  }

  async function runShop(id: string) {
    const task = await runShopCollect(id)
    _setLinkStatus('shop', id, 'queued')
    _startPolling('shop', id, task)
    ElMessage.info('采集任务已启动')
    return task
  }

  /** 轮询批量采集任务直到完成，完成后刷新店铺列表并切到"本次采集" */
  function _pollBatchUntilDone(taskId: string): Promise<void> {
    return new Promise((resolve) => {
      const timer = setInterval(async () => {
        try {
          const task = await getCollectTask(taskId)
          if (task.status === 'success') {
            clearInterval(timer)
            // 切筛选 + 刷新分析页数据
            const analysisStore = useAnalysisStore()
            analysisStore.collectStatusFilter = 'current'
            await analysisStore.load(true)
            // 刷新链接列表状态
            await loadShops()
            resolve()
          } else if (task.status === 'failed') {
            clearInterval(timer)
            ElMessage.error(`批量采集失败: ${task.message || ''}`)
            await loadShops()
            resolve()
          }
          // 'queued' / 'running' → 继续轮询
        } catch {
          clearInterval(timer)
          resolve()
        }
      }, POLL_INTERVAL_MS)
    })
  }

  async function runBatchShops(shopIds: string[], silent = false) {
    if (shopIds.length === 0) return

    // 获取店铺链接的 URL
    const urls = shopIds
      .map(id => shopLinks.value.find(s => s.id === id)?.url)
      .filter((url): url is string => !!url)

    if (urls.length === 0) {
      ElMessage.warning('未找到有效的店铺链接')
      return
    }

    try {
      const result = await runBatchShopCollect(urls)
      if (!silent) {
        ElMessage.success(`批量采集已启动: 成功 ${result.collected}，失败 ${result.failed}`)
      }

      // 轮询等待批量任务完成 → 内部会自动切筛选 + 刷新数据
      const taskId = result.task_ids?.[0]
      if (taskId) {
        await _pollBatchUntilDone(taskId)
      } else {
        await loadShops()
      }
    } catch (error) {
      if (!silent) ElMessage.error('批量采集启动失败')
      throw error
    }
  }

  async function importShopsExcel(file: File, linkColumn = '店铺链接', sheetName?: string) {
    const result = await importShopsExcelApi(file, linkColumn, sheetName)
    ElMessage.success(`新增 ${result.inserted}，跳过 ${result.skipped}`)
    await loadShops()
    return result
  }

  async function loadItems() {
    loadingItems.value = true
    try {
      itemLinks.value = (await listItemLinks()).items
    } finally {
      loadingItems.value = false
    }
  }

  async function addItem(data: { url: string; note?: string }) {
    const link = await createItemLink(data)
    itemLinks.value.unshift(link)
    ElMessage.success('已添加')
  }

  async function editItem(id: string, data: { url?: string; note?: string }) {
    const updated = await updateItemLink(id, data)
    const i = itemLinks.value.findIndex((x) => x.id === id)
    if (i >= 0) itemLinks.value[i] = updated
    ElMessage.success('已更新')
  }

  async function removeItem(id: string) {
    await deleteItemLink(id)
    itemLinks.value = itemLinks.value.filter((x) => x.id !== id)
    _stopPolling(id)
    ElMessage.success('已删除')
  }

  async function runItem(id: string) {
    const task = await runItemCollect(id)
    _setLinkStatus('item', id, 'queued')
    _startPolling('item', id, task)
    ElMessage.info('采集任务已启动')
    return task
  }

  /** B3: 切走采集页时停掉所有定时器，避免后台空轮询。
   *  注意：仅停轮询，不影响后端任务；下次进入页面调 loadShops/loadItems 仍能拿到 lastStatus。 */
  function stopAllPolling() {
    for (const id of Object.keys(runningTasks.value)) {
      const t = runningTasks.value[id]
      if (t?.timer) clearInterval(t.timer)
    }
    runningTasks.value = {}
  }

  return {
    shopLinks,
    itemLinks,
    loadingShops,
    loadingItems,
    runningTasks,
    loadShops,
    addShop,
    editShop,
    removeShop,
    runShop,
    runBatchShops,
    importShopsExcel,
    loadItems,
    addItem,
    editItem,
    removeItem,
    runItem,
    stopAllPolling,
  }
})
