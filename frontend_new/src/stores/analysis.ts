import { defineStore } from 'pinia'
import { computed, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { fetchAnalysis, fetchRaw, importAnalyze } from '@/api/analysis'
import { renameShop, saveShopGroups } from '@/api/shop-groups'
import { batchDeleteShops, deleteShop } from '@/api/shops'
import { getShopConfig, saveShopConfig, setShopScanLimit } from '@/api/settings'
import type { AnalysisResponse, ConfigResponse, GroupConfig, ItemHistory, ItemView, ShopView } from '@/api/types'
import { sortItems, type ItemSortField } from '@/utils/sort'

function cloneGroupConfig(config: GroupConfig): GroupConfig {
  return {
    groups: config.groups.map((group) => ({ ...group })),
    assignments: { ...config.assignments },
  }
}

function isDefaultGroupName(name: string) {
  return name === '未分组'
}

export const useAnalysisStore = defineStore('analysis', () => {
  const data = ref<AnalysisResponse | null>(null)
  const loading = ref(false)
  const selectedShopKey = ref<string | null>(null)
  const selectedItemId = ref<string | null>(null)
  const itemSort = ref<ItemSortField>('wantDelta')
  const groupFilter = ref<string>('all')
  const keyword = ref('')
  const collectStatusFilter = ref<'all' | 'current' | 'collected'>('all')
  const shopSortBy = ref<'wantDelta' | 'viewDelta' | 'totalWant' | 'totalView' | 'lastScanAt'>('wantDelta')
  const config = ref<ConfigResponse>({ defaultScanLimit: 100 })

  const shops = computed<ShopView[]>(() => {
    if (!data.value?.shops) return []
    let list = data.value.shops
    if (groupFilter.value !== 'all') {
      list = list.filter((s) => String(s.groupId) === String(groupFilter.value))
    }
    if (keyword.value) {
      const kw = keyword.value.toLowerCase()
      list = list.filter(
        (s) =>
          (s.shopName || '').toLowerCase().includes(kw) ||
          (s.groupName || '').toLowerCase().includes(kw),
      )
    }
    if (collectStatusFilter.value !== 'all') {
      if (collectStatusFilter.value === 'current') {
        list = list.filter((s) => s.isCurrentBatch)
      } else if (collectStatusFilter.value === 'collected') {
        list = list.filter((s) => !s.isCurrentBatch && !!s.lastScanAt)
      }
    }
    // 排序
    list = [...list].sort((a, b) => {
      switch (shopSortBy.value) {
        case 'wantDelta':
          return (b.stats?.wantDelta || 0) - (a.stats?.wantDelta || 0)
        case 'viewDelta':
          return (b.stats?.viewDelta || 0) - (a.stats?.viewDelta || 0)
        case 'totalWant':
          return (b.stats?.totalWant || 0) - (a.stats?.totalWant || 0)
        case 'totalView':
          return (b.stats?.totalView || 0) - (a.stats?.totalView || 0)
        case 'lastScanAt':
          return (b.lastScanAt || '').localeCompare(a.lastScanAt || '')
        default:
          return 0
      }
    })
    return list
  })

  const groups = computed(() => (data.value?.shopGroups?.groups || []).filter((g) => !isDefaultGroupName(g.name)))

  const selectedShop = computed<ShopView | null>(() =>
    shops.value.find((s) => s.shopKey === selectedShopKey.value) || null,
  )

  const sortedItems = computed<ItemView[]>(() => {
    if (!selectedShop.value) return []
    return sortItems(selectedShop.value.items, itemSort.value, selectedShop.value.itemHistories)
  })

  const selectedItem = computed<ItemView | null>(() =>
    sortedItems.value.find((i) => i.itemId === selectedItemId.value) || null,
  )

  const selectedHistory = computed<ItemHistory | null>(() => {
    if (!selectedShop.value || !selectedItemId.value) return null
    return selectedShop.value.itemHistories?.[selectedItemId.value] || null
  })

  const totals = computed(() => {
    const s = data.value?.shops || []
    const totalWant = s.reduce((acc, x) => acc + (x.stats?.totalWant || 0), 0)
    const totalView = s.reduce((acc, x) => acc + (x.stats?.totalView || 0), 0)
    const wantDelta = s.reduce((acc, x) => acc + (x.stats?.wantDelta || 0), 0)
    const viewDelta = s.reduce((acc, x) => acc + (x.stats?.viewDelta || 0), 0)
    const onSaleDelta = s.reduce((acc, x) => acc + (x.stats?.onSaleDelta || 0), 0)
    return { totalWant, totalView, wantDelta, viewDelta, onSaleDelta }
  })

  async function load(refresh = false) {
    loading.value = true
    try {
      data.value = await fetchAnalysis(refresh)
      if (!selectedShopKey.value && shops.value[0]) {
        selectedShopKey.value = shops.value[0].shopKey
      }
      if (selectedShop.value && !selectedItemId.value && sortedItems.value[0]) {
        selectedItemId.value = sortedItems.value[0].itemId
      }
    } finally {
      loading.value = false
    }
  }

  function selectShop(key: string) {
    selectedShopKey.value = key
    selectedItemId.value = sortedItems.value[0]?.itemId || null
  }

  function selectItem(id: string) {
    selectedItemId.value = id
  }

  async function loadConfig() {
    try {
      config.value = await getShopConfig()
    } catch {
      // 默认值
    }
  }

  async function updateConfig(defaultScanLimit: number) {
    config.value = await saveShopConfig({ defaultScanLimit })
    ElMessage.success('已更新全局默认采集上限')
  }

  async function updateShopScanLimit(shopKey: string, scanLimit: number | null) {
    await setShopScanLimit(shopKey, scanLimit)
    if (data.value) {
      const shop = data.value.shops.find((s) => s.shopKey === shopKey)
      if (shop) shop.scanLimit = scanLimit
    }
  }

  async function rename(shopKey: string, name: string) {
    await renameShop(shopKey, name)
    if (data.value) {
      const shop = data.value.shops.find((s) => s.shopKey === shopKey)
      if (shop) {
        shop.shopName = name
        shop.shopNameCustomized = true
      }
    }
    ElMessage.success('已更新店铺名称')
  }

  async function removeShop(shopKey: string) {
    await deleteShop(shopKey)
    if (data.value) {
      data.value.shops = data.value.shops.filter((s) => s.shopKey !== shopKey)
      data.value.shopCount = data.value.shops.length
    }
    if (selectedShopKey.value === shopKey) {
      selectedShopKey.value = shops.value[0]?.shopKey || null
      selectedItemId.value = sortedItems.value[0]?.itemId || null
    }
    ElMessage.success('已删除店铺')
  }

  async function batchRemoveShops(shopKeys: string[]) {
    if (shopKeys.length === 0) return
    await batchDeleteShops(shopKeys)
    if (data.value) {
      const keySet = new Set(shopKeys)
      data.value.shops = data.value.shops.filter((s) => !keySet.has(s.shopKey))
      data.value.shopCount = data.value.shops.length
    }
    if (selectedShopKey.value && shopKeys.includes(selectedShopKey.value)) {
      selectedShopKey.value = shops.value[0]?.shopKey || null
      selectedItemId.value = sortedItems.value[0]?.itemId || null
    }
    ElMessage.success(`已删除 ${shopKeys.length} 个店铺`)
  }

  async function saveGroups(config: GroupConfig) {
    const next = await saveShopGroups(config)
    if (data.value) data.value.shopGroups = next
    ElMessage.success('分组已保存')
  }

  async function saveGroupsAndReload(config: GroupConfig) {
    await saveGroups(config)
    await load(true)
  }

  async function createGroup(name: string) {
    if (!data.value) return
    const trimmed = name.trim()
    if (!trimmed) return
    const next = cloneGroupConfig(data.value.shopGroups)
    if (next.groups.some((group) => group.name === trimmed)) {
      ElMessage.warning('分组已存在')
      return
    }
    next.groups.push({ id: `g_${Date.now()}`, name: trimmed })
    await saveGroupsAndReload(next)
  }

  async function renameGroup(groupId: string, name: string) {
    if (!data.value) return
    const trimmed = name.trim()
    if (!trimmed) return
    const next = cloneGroupConfig(data.value.shopGroups)
    const group = next.groups.find((item) => String(item.id) === String(groupId))
    if (!group || isDefaultGroupName(group.name)) return
    group.name = trimmed
    await saveGroupsAndReload(next)
  }

  async function removeGroup(groupId: string) {
    if (!data.value) return
    const next = cloneGroupConfig(data.value.shopGroups)
    const removing = next.groups.find((group) => String(group.id) === String(groupId))
    if (!removing || isDefaultGroupName(removing.name)) return
    next.groups = next.groups.filter((group) => String(group.id) !== String(groupId))
    Object.keys(next.assignments).forEach((shopKey) => {
      if (String(next.assignments[shopKey]) === String(groupId)) {
        delete next.assignments[shopKey]
      }
    })
    await saveGroupsAndReload(next)
  }

  async function assignShopGroup(shopKey: string, groupId: string) {
    if (!data.value) return
    const next = cloneGroupConfig(data.value.shopGroups)
    if (groupId) {
      next.assignments[shopKey] = groupId
    } else {
      delete next.assignments[shopKey]
    }
    await saveGroupsAndReload(next)
  }

  async function assignShopsGroup(shopKeys: string[], groupId: string) {
    if (!data.value || shopKeys.length === 0) return
    const next = cloneGroupConfig(data.value.shopGroups)
    shopKeys.forEach((key) => {
      if (groupId) {
        next.assignments[key] = groupId
      } else {
        delete next.assignments[key]
      }
    })
    await saveGroupsAndReload(next)
  }

  async function exportData() {
    const raw = await fetchRaw()
    const blob = new Blob([JSON.stringify(raw, null, 2)], { type: 'application/json' })
    const a = document.createElement('a')
    a.href = URL.createObjectURL(blob)
    a.download = `goofish-${new Date().toISOString().slice(0, 19).replace(/[:T]/g, '-')}.json`
    a.click()
    URL.revokeObjectURL(a.href)
  }

  async function importData(file: File) {
    const text =
      typeof file.text === 'function'
        ? await file.text()
        : await new Promise<string>((resolve, reject) => {
            const reader = new FileReader()
            reader.onload = () => resolve(String(reader.result || ''))
            reader.onerror = () => reject(reader.error)
            reader.readAsText(file)
          })
    const payload = JSON.parse(text)
    data.value = await importAnalyze(payload)
    ElMessage.success('导入成功')
  }

  return {
    data,
    loading,
    selectedShopKey,
    selectedItemId,
    itemSort,
    groupFilter,
    keyword,
    collectStatusFilter,
    shopSortBy,
    shops,
    groups,
    selectedShop,
    sortedItems,
    selectedItem,
    selectedHistory,
    config,
    totals,
    load,
    loadConfig,
    updateConfig,
    updateShopScanLimit,
    selectShop,
    selectItem,
    rename,
    removeShop,
    batchRemoveShops,
    saveGroups,
    createGroup,
    renameGroup,
    removeGroup,
    assignShopGroup,
    assignShopsGroup,
    exportData,
    importData,
  }
})
