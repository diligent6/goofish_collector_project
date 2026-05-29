import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import { fetchAnalysis, saveShopGroups, renameShop, exportData as exportDataApi, importData as importDataApi } from '../api/index.js'
import { error as notifyError } from '../utils/notification.js'

export const useAnalysisStore = defineStore('analysis', () => {
  const analysisData = ref(null)
  const selectedShopKey = ref(null)
  const selectedItemId = ref(null)
  const itemListSort = ref('want_delta')
  const shopGroupFilter = ref('all')
  const searchKeyword = ref('')

  const globalMeta = computed(() => {
    if (!analysisData.value) return '加载中...'
    return `共 ${analysisData.value.shopCount} 个店铺 · ${analysisData.value.shops?.length || 0} 个显示 · 更新于 ${analysisData.value.exportedAtDisplay || '-'}`
  })

  const shopGroups = computed(() => {
    return analysisData.value?.shopGroups?.groups || []
  })

  const defaultGroupId = computed(() => {
    return shopGroups.value.find(g => g.name === '未分组')?.id || ''
  })

  const shops = computed(() => {
    if (!analysisData.value?.shops) return []
    let result = analysisData.value.shops

    if (shopGroupFilter.value !== 'all') {
      const target = String(shopGroupFilter.value)
      result = result.filter(s => String(s.groupId) === target)
    }

    if (searchKeyword.value) {
      const kw = searchKeyword.value.toLowerCase()
      result = result.filter(s =>
        (s.shopName || '').toLowerCase().includes(kw) ||
        (s.groupName || '').toLowerCase().includes(kw)
      )
    }

    return result
  })

  const selectedShop = computed(() => {
    if (!analysisData.value?.shops || !selectedShopKey.value) return null
    return analysisData.value.shops.find(s => s.shopKey === selectedShopKey.value)
  })

  const selectedItem = computed(() => {
    if (!selectedShop.value || !selectedItemId.value) return null
    return selectedShop.value.items.find(i => i.itemId === selectedItemId.value)
  })

  const selectedItemHistory = computed(() => {
    if (!selectedShop.value || !selectedItemId.value) return null
    return selectedShop.value.itemHistories?.[selectedItemId.value]
  })

  const shopCount = computed(() => analysisData.value?.shopCount || analysisData.value?.shops?.length || 0)

  const totalWantCount = computed(() => {
    if (!analysisData.value?.shops) return 0
    return analysisData.value.shops.reduce((sum, s) => sum + (s.wantCount || 0), 0)
  })

  const totalViewCount = computed(() => {
    if (!analysisData.value?.shops) return 0
    return analysisData.value.shops.reduce((sum, s) => sum + (s.viewCount || 0), 0)
  })

  const overallInquiryRate = computed(() => {
    if (!totalViewCount.value || totalViewCount.value === 0) return '0.00%'
    return ((totalWantCount.value / totalViewCount.value) * 100).toFixed(2) + '%'
  })

  function getFirstItemId(shop) {
    const items = shop?.items || []
    if (!items.length) return null

    const histories = shop?.itemHistories || {}
    const lastRec = id => histories[id]?.records?.slice(-1)[0]

    const list = [...items]
    switch (itemListSort.value) {
      case 'want_delta':
        return [...list].sort((a,b) => (lastRec(b.itemId)?.wantDelta||0) - (lastRec(a.itemId)?.wantDelta||0))[0]?.itemId || null
      case 'view_delta':
        return [...list].sort((a,b) => (lastRec(b.itemId)?.viewDelta||0) - (lastRec(a.itemId)?.viewDelta||0))[0]?.itemId || null
      case 'want_count':
        return [...list].sort((a,b) => b.wantCount - a.wantCount)[0]?.itemId || null
      case 'view_count':
        return [...list].sort((a,b) => b.viewCount - a.viewCount)[0]?.itemId || null
      case 'inquiry_rate':
        return [...list].sort((a,b) => {
          const ra = a.viewCount > 0 ? a.wantCount/a.viewCount : 0
          const rb = b.viewCount > 0 ? b.wantCount/b.viewCount : 0
          return rb - ra
        })[0]?.itemId || null
      default:
        return [...list].sort((a,b) => (lastRec(b.itemId)?.wantDelta||0) - (lastRec(a.itemId)?.wantDelta||0))[0]?.itemId || null
    }
  }

  async function loadAnalysis(refresh = false) {
    analysisData.value = await fetchAnalysis(refresh)
    selectedShopKey.value = analysisData.value.shops?.[0]?.shopKey || null
    selectedItemId.value = getFirstItemId(analysisData.value.shops?.[0])
  }

  async function saveShopGroupsConfig(config) {
    analysisData.value.shopGroups = await saveShopGroups(config)
    syncShopGroupAssignments()
  }

  // Re-sync every shop.groupId / groupName from the authoritative shopGroups state.
  // Called after any save so temp ids get replaced with real DB ids cleanly.
  function syncShopGroupAssignments() {
    const groups = analysisData.value?.shopGroups?.groups || []
    const assigns = analysisData.value?.shopGroups?.assignments || {}
    const groupNameById = Object.fromEntries(groups.map(g => [String(g.id), g.name]))
    const fallbackId = groups.find(g => g.name === '未分组')?.id || ''

    for (const shop of analysisData.value?.shops || []) {
      let gid = assigns[shop.shopKey]
      if (gid === undefined || !groupNameById[String(gid)]) gid = fallbackId
      shop.groupId = String(gid)
      shop.groupName = groupNameById[String(gid)] || '未分组'
    }
  }

  async function assignShopToGroup(shopKey, groupId) {
    const newId = String(groupId)
    const shop = analysisData.value.shops.find(s => s.shopKey === shopKey)
    
    const originalGroupId = shop?.groupId
    const originalGroupName = shop?.groupName
    const originalAssignment = analysisData.value.shopGroups.assignments[shopKey]

    analysisData.value.shopGroups.assignments[shopKey] = newId
    if (shop) {
      shop.groupId = newId
      shop.groupName = shopGroups.value.find(g => String(g.id) === newId)?.name || '未分组'
    }
    try {
      await saveShopGroupsConfig(analysisData.value.shopGroups)
    } catch (e) {
      if (shop) {
        shop.groupId = originalGroupId
        shop.groupName = originalGroupName
      }
      analysisData.value.shopGroups.assignments[shopKey] = originalAssignment
      notifyError(e.message)
      throw e
    }
  }

  async function saveShopDisplayName(shopKey, shopName) {
    const result = await renameShop(shopKey, shopName)
    const shop = analysisData.value?.shops.find(s => s.shopKey === shopKey)
    if (shop) {
      shop.shopName = result.shopName
      shop.shopNameCustomized = true
    }
  }

  async function exportData() {
    const result = await exportDataApi()
    const url = URL.createObjectURL(result.blob)
    const a = document.createElement('a')
    a.href = url
    a.download = result.filename
    a.click()
    URL.revokeObjectURL(url)
  }

  async function importData(file) {
    const text = await file.text()
    analysisData.value = await importDataApi(text)
    selectedShopKey.value = analysisData.value.shops?.[0]?.shopKey || null
    selectedItemId.value = getFirstItemId(analysisData.value.shops?.[0])
  }

  function selectShop(shopKey) {
    const shop = analysisData.value?.shops?.find(s => s.shopKey === shopKey)
    if (shop) {
      selectedShopKey.value = shopKey
      selectedItemId.value = getFirstItemId(shop)
    } else {
      selectedShopKey.value = null
      selectedItemId.value = null
    }
  }

  function selectItem(itemId) {
    if (selectedShop.value?.items.find(i => i.itemId === itemId)) {
      selectedItemId.value = itemId
    } else {
      selectedItemId.value = null
    }
  }

  function refreshData() {
    loadAnalysis(true).catch(e => notifyError(e.message))
  }

  function handleAddGroup(name) {
    if (shopGroups.value.some(g => g.name === name)) {
      throw new Error('已存在同名分组')
    }
    analysisData.value.shopGroups.groups.push({ id: `g_${Date.now()}`, name })
    saveShopGroupsConfig(analysisData.value.shopGroups).catch(e => notifyError(e.message))
  }

  function handleUpdateGroup() {
    saveShopGroupsConfig(analysisData.value.shopGroups).catch(e => notifyError(e.message))
  }

  function handleDeleteGroup(group) {
    const removedId = String(group.id)
    const fallbackId = defaultGroupId.value
    analysisData.value.shopGroups.groups = analysisData.value.shopGroups.groups.filter(g => String(g.id) !== removedId)
    for (const sk of Object.keys(analysisData.value.shopGroups.assignments)) {
      if (String(analysisData.value.shopGroups.assignments[sk]) === removedId) {
        if (fallbackId) {
          analysisData.value.shopGroups.assignments[sk] = fallbackId
        } else {
          delete analysisData.value.shopGroups.assignments[sk]
        }
      }
    }
    if (String(shopGroupFilter.value) === removedId) shopGroupFilter.value = 'all'
    syncShopGroupAssignments()
    saveShopGroupsConfig(analysisData.value.shopGroups).catch(e => notifyError(e.message))
  }

  return {
    analysisData,
    selectedShopKey,
    selectedItemId,
    itemListSort,
    shopGroupFilter,
    searchKeyword,
    globalMeta,
    shopGroups,
    defaultGroupId,
    shops,
    selectedShop,
    selectedItem,
    selectedItemHistory,
    shopCount,
    totalWantCount,
    totalViewCount,
    overallInquiryRate,
    loadAnalysis,
    saveShopGroupsConfig,
    assignShopToGroup,
    saveShopDisplayName,
    exportData,
    importData,
    selectShop,
    selectItem,
    refreshData,
    handleAddGroup,
    handleUpdateGroup,
    handleDeleteGroup
  }
})
