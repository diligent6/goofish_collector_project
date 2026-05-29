<template>
  <div class="page" :class="{ dark: isDark }">
    <!-- 顶部导航 -->
    <header class="topbar">
      <div class="topbar-left">
        <div class="logo-icon">
          <svg width="20" height="20" viewBox="0 0 24 24" fill="none">
            <rect x="2" y="12" width="4" height="10" rx="1" fill="currentColor"/>
            <rect x="8" y="7" width="4" height="15" rx="1" fill="currentColor"/>
            <rect x="14" y="3" width="4" height="19" rx="1" fill="currentColor"/>
            <rect x="20" y="9" width="4" height="13" rx="1" fill="currentColor" opacity="0.5"/>
          </svg>
        </div>
        <span class="brand">闲鱼商品监控</span>
        <span class="version">v2.0</span>
      </div>
      <div class="topbar-center">{{ analysisStore.globalMeta }}</div>
      <div class="topbar-right">
        <button class="tb-btn" @click="toggleTheme" :title="isDark ? '切换亮色' : '切换暗色'">
          <span>{{ isDark ? '☀' : '🌙' }}</span>
        </button>
        <button class="tb-btn" @click="analysisStore.refreshData">
          <span>↺</span> 刷新
        </button>
        <button class="tb-btn" @click="analysisStore.exportData">
          <span>↓</span> 导出
        </button>
        <label class="tb-btn">
          <input ref="importInput" type="file" accept=".json" hidden @change="handleImport" />
          <span>↑</span> 导入
        </label>
      </div>
    </header>

    <!-- ShopHero -->
    <ShopHero
      :shop="analysisStore.selectedShop"
      @edit-shop-name="handleEditShopName"
    />

    <!-- 三栏主体 -->
    <div class="main-body">
      <div class="col-shops">
        <ShopList
          :shops="analysisStore.shops"
          :groups="analysisStore.shopGroups"
          :selected-shop-key="analysisStore.selectedShopKey"
          :group-filter="analysisStore.shopGroupFilter"
          :search-keyword="analysisStore.searchKeyword"
          @select-shop="analysisStore.selectShop"
          @assign-shop="analysisStore.assignShopToGroup"
          @edit-shop-name="handleEditShopName"
          @open-group-manager="showGroupModal = true"
          @update:group-filter="analysisStore.shopGroupFilter = $event"
          @update:search-keyword="analysisStore.searchKeyword = $event"
        />
      </div>
      <div class="col-items">
        <ItemList
          :selected-shop="analysisStore.selectedShop"
          :selected-item-id="analysisStore.selectedItemId"
          :sort-by="analysisStore.itemListSort"
          @select-item="analysisStore.selectItem"
          @update:sort-by="analysisStore.itemListSort = $event"
        />
      </div>
      <div class="col-detail">
        <ItemDetail
          :item="analysisStore.selectedItem"
          :history="analysisStore.selectedItemHistory"
          :shop-name="analysisStore.selectedShop?.shopName"
          @show-records-modal="showRecordsModal = true"
        />
      </div>
    </div>

    <RecordsModal
      :visible="showRecordsModal"
      :history="analysisStore.selectedItemHistory"
      @close="showRecordsModal = false"
    />
    <GroupManager
      :visible="showGroupModal"
      :groups="analysisStore.shopGroups"
      :shops="analysisStore.shops"
      @close="showGroupModal = false"
      @add-group="handleAddGroup"
      @update-group="analysisStore.handleUpdateGroup"
      @delete-group="analysisStore.handleDeleteGroup"
      @assign-shop="analysisStore.assignShopToGroup"
    />
    <ShopNameEdit
      :visible="editingShopName"
      :value="editingShopNameValue"
      @save="handleSaveShopName"
      @cancel="cancelEditShopName"
    />
    <Snackbar ref="snackbarRef" />
  </div>
</template>

<script setup>
import { ref, computed, onMounted, nextTick } from 'vue'
import { useAnalysisStore } from '../stores/analysis.js'
import { setNotificationInstance, error as notifyError } from '../utils/notification.js'
import ShopHero from '../components/ShopHero.vue'
import ShopList from '../components/ShopList.vue'
import ItemList from '../components/ItemList.vue'
import ItemDetail from '../components/ItemDetail.vue'
import GroupManager from '../components/GroupManager.vue'
import RecordsModal from '../components/RecordsModal.vue'
import ShopNameEdit from '../components/ShopNameEdit.vue'
import Snackbar from '../components/Snackbar.vue'

const analysisStore = useAnalysisStore()
const showRecordsModal = ref(false)
const showGroupModal = ref(false)
const editingShopName = ref(false)
const editingShopKey = ref('')
const editingShopNameValue = ref('')
const snackbarRef = ref(null)
const isDark = ref(localStorage.getItem('theme') === 'dark')

function toggleTheme() {
  isDark.value = !isDark.value
  const theme = isDark.value ? 'dark' : 'light'
  localStorage.setItem('theme', theme)
  document.documentElement.setAttribute('data-theme', theme)
}

function handleImport(e) {
  const file = e.target.files?.[0]
  if (!file) return
  analysisStore.importData(file).catch(err => notifyError(err.message))
  e.target.value = ''
}
function handleAddGroup(name) {
  try { analysisStore.handleAddGroup(name) } catch (e) { notifyError(e.message) }
}
function handleEditShopName(shop) {
  const s = shop || analysisStore.selectedShop
  if (!s) return
  editingShopKey.value = s.shopKey
  editingShopNameValue.value = s.shopName
  editingShopName.value = true
}
function cancelEditShopName() {
  editingShopName.value = false
  editingShopKey.value = ''
  editingShopNameValue.value = ''
}
async function handleSaveShopName(name) {
  if (!name) { notifyError('店铺名称不能为空'); return }
  try {
    await analysisStore.saveShopDisplayName(editingShopKey.value, name)
    cancelEditShopName()
  } catch (e) { notifyError(e.message) }
}

onMounted(() => {
  nextTick(() => { if (snackbarRef.value) setNotificationInstance(snackbarRef.value) })
  analysisStore.loadAnalysis().catch(() => notifyError('数据加载失败，请刷新重试'))
})
</script>

<style>
*, *::before, *::after { box-sizing: border-box; }
html, body, #app { margin: 0; padding: 0; height: 100%; }
.v-application { background: transparent !important; }
.v-main { padding: 0 !important; }
</style>

<style scoped>
.page {
  min-height: 100vh;
  height: 100vh;
  background: var(--bg);
  display: flex;
  flex-direction: column;
  font-family: -apple-system, BlinkMacSystemFont, 'PingFang SC', 'Microsoft YaHei', sans-serif;
  color: var(--text-primary);
  overflow: hidden;
}

/* 顶部导航 */
.topbar {
  height: 48px;
  background: var(--surface);
  border-bottom: 1px solid var(--border);
  display: flex;
  align-items: center;
  padding: 0 20px;
  flex-shrink: 0;
  gap: 0;
}

.topbar-left { display: flex; align-items: center; gap: 8px; min-width: 200px; }
.logo-icon {
  width: 32px; height: 32px;
  background: var(--primary);
  border-radius: 8px;
  display: flex; align-items: center; justify-content: center;
  color: white;
}
.brand { font-size: 15px; font-weight: 700; color: var(--text-primary); }
.version {
  font-size: 11px; color: var(--primary);
  background: var(--primary-soft); padding: 1px 6px; border-radius: 4px;
  font-weight: 600;
}

.topbar-center {
  flex: 1; text-align: center;
  font-size: 13px; color: var(--text-muted);
}

.topbar-right { display: flex; gap: 6px; align-items: center; min-width: 200px; justify-content: flex-end; }
.tb-btn {
  display: flex; align-items: center; gap: 4px;
  padding: 5px 12px; font-size: 13px;
  border: 1px solid var(--border); border-radius: 6px;
  background: var(--surface); color: var(--text-secondary); cursor: pointer;
  transition: all 0.15s; white-space: nowrap;
}
.tb-btn:hover { border-color: var(--primary); color: var(--primary); }

/* 三栏主体 */
.main-body {
  flex: 1;
  display: grid;
  grid-template-columns: 210px 260px 1fr;
  gap: 10px;
  padding: 10px 16px 12px;
  min-height: 0;
  overflow: hidden;
}
.col-shops, .col-items, .col-detail {
  min-height: 0; overflow: hidden; display: flex; flex-direction: column;
}
</style>
