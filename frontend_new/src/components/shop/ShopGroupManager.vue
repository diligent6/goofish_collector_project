<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Check, Close, Delete, Edit, Plus, Search } from '@element-plus/icons-vue'
import { useAnalysisStore } from '@/stores/analysis'

const store = useAnalysisStore()
const visible = defineModel<boolean>('visible', { default: false })

// ---------- 分组管理区 ----------
const newGroupName = ref('')
const editingId = ref<string | null>(null)
const editName = ref('')

const groups = computed(() => store.groups)

async function handleCreate() {
  const name = newGroupName.value.trim()
  if (!name) return
  await store.createGroup(name)
  newGroupName.value = ''
}

function startEdit(id: string, name: string) {
  editingId.value = id
  editName.value = name
}

async function saveEdit(id: string) {
  const trimmed = editName.value.trim()
  if (!trimmed) return
  await store.renameGroup(id, trimmed)
  editingId.value = null
}

function cancelEdit() {
  editingId.value = null
}

async function handleRemove(id: string, name: string) {
  try {
    await ElMessageBox.confirm(
      `确定删除分组「${name}」？已分配该分组的店铺将变为未分组。`,
      '删除分组',
      { type: 'warning', confirmButtonText: '删除', cancelButtonText: '取消' },
    )
    await store.removeGroup(id)
  } catch { /* cancel */ }
}

// ---------- 店铺分配区 ----------
const shopKeyword = ref('')
const shopGroupFilter = ref<string>('all')
const selectedShopKeys = ref<string[]>([])
const batchTargetGroup = ref<string>('')

const allShops = computed(() => store.data?.shops || [])

const filteredShops = computed(() => {
  let list = allShops.value
  if (shopGroupFilter.value !== 'all') {
    if (shopGroupFilter.value === 'none') {
      list = list.filter((s) => !s.groupId)
    } else {
      list = list.filter((s) => String(s.groupId) === String(shopGroupFilter.value))
    }
  }
  if (shopKeyword.value.trim()) {
    const kw = shopKeyword.value.trim().toLowerCase()
    list = list.filter((s) => (s.shopName || '').toLowerCase().includes(kw))
  }
  return list
})

const allFilteredSelected = computed({
  get: () =>
    filteredShops.value.length > 0 &&
    filteredShops.value.every((s) => selectedShopKeys.value.includes(s.shopKey)),
  set: (val: boolean) => {
    if (val) {
      const set = new Set(selectedShopKeys.value)
      filteredShops.value.forEach((s) => set.add(s.shopKey))
      selectedShopKeys.value = Array.from(set)
    } else {
      const filteredKeys = new Set(filteredShops.value.map((s) => s.shopKey))
      selectedShopKeys.value = selectedShopKeys.value.filter((k) => !filteredKeys.has(k))
    }
  },
})

const someFilteredSelected = computed(
  () =>
    filteredShops.value.some((s) => selectedShopKeys.value.includes(s.shopKey)) &&
    !allFilteredSelected.value,
)

function toggleSelectShop(shopKey: string, checked: boolean) {
  if (checked) {
    if (!selectedShopKeys.value.includes(shopKey)) {
      selectedShopKeys.value = [...selectedShopKeys.value, shopKey]
    }
  } else {
    selectedShopKeys.value = selectedShopKeys.value.filter((k) => k !== shopKey)
  }
}

function clearSelection() {
  selectedShopKeys.value = []
}

async function handleBatchMove() {
  if (selectedShopKeys.value.length === 0) {
    ElMessage.warning('请先选择店铺')
    return
  }
  await store.assignShopsGroup(selectedShopKeys.value, batchTargetGroup.value)
  ElMessage.success(`已为 ${selectedShopKeys.value.length} 个店铺更新分组`)
  selectedShopKeys.value = []
  batchTargetGroup.value = ''
}

async function handleRowGroupChange(shopKey: string, groupId: string) {
  await store.assignShopGroup(shopKey, groupId)
}

function resetState() {
  newGroupName.value = ''
  editingId.value = null
  editName.value = ''
  shopKeyword.value = ''
  shopGroupFilter.value = 'all'
  selectedShopKeys.value = []
  batchTargetGroup.value = ''
}

watch(visible, (val) => {
  if (val) {
    if (!store.data) store.load(true)
  } else {
    resetState()
  }
})

onMounted(() => {
  if (visible.value && !store.data) store.load(true)
})
</script>

<template>
  <ElDialog
    v-model="visible"
    title="店铺分组管理"
    width="780px"
    :close-on-click-modal="false"
    class="sgm-dialog"
    top="6vh"
  >
    <!-- 上块：分组管理 -->
    <section class="sgm-section">
      <header class="sgm-section__head">
        <div class="sgm-section__title-wrap">
          <span class="sgm-section__title">分组管理</span>
          <span class="sgm-section__count">{{ groups.length }} 个分组</span>
        </div>
        <div class="sgm-create">
          <ElInput
            v-model="newGroupName"
            placeholder="输入新分组名称"
            size="small"
            class="sgm-create__input"
            @keyup.enter="handleCreate"
          />
          <ElButton
            type="primary"
            size="small"
            :icon="Plus"
            :disabled="!newGroupName.trim()"
            @click="handleCreate"
          >
            新建
          </ElButton>
        </div>
      </header>

      <div class="sgm-chips">
        <div v-if="groups.length === 0" class="sgm-empty sgm-empty--inline">
          暂无分组，新建后可批量分配店铺
        </div>
        <div
          v-for="g in groups"
          v-else
          :key="g.id"
          class="sgm-chip"
          :class="{ 'sgm-chip--editing': editingId === g.id }"
        >
          <template v-if="editingId === g.id">
            <ElInput
              v-model="editName"
              size="small"
              class="sgm-chip__input"
              @keyup.enter="saveEdit(g.id)"
              @keyup.esc="cancelEdit"
            />
            <button
              class="sgm-chip__icon-btn sgm-chip__icon-btn--ok"
              title="保存"
              @click="saveEdit(g.id)"
            >
              <ElIcon><Check /></ElIcon>
            </button>
            <button
              class="sgm-chip__icon-btn"
              title="取消"
              @click="cancelEdit"
            >
              <ElIcon><Close /></ElIcon>
            </button>
          </template>
          <template v-else>
            <span class="sgm-chip__name" :title="g.name">{{ g.name }}</span>
            <button
              class="sgm-chip__icon-btn"
              title="重命名"
              @click="startEdit(g.id, g.name)"
            >
              <ElIcon><Edit /></ElIcon>
            </button>
            <button
              class="sgm-chip__icon-btn sgm-chip__icon-btn--danger"
              title="删除"
              @click="handleRemove(g.id, g.name)"
            >
              <ElIcon><Delete /></ElIcon>
            </button>
          </template>
        </div>
      </div>
    </section>

    <!-- 下块：店铺分组分配 -->
    <section class="sgm-section sgm-section--shops">
      <header class="sgm-section__head">
        <div class="sgm-section__title-wrap">
          <span class="sgm-section__title">店铺分组分配</span>
          <span class="sgm-section__count">
            共 {{ allShops.length }} 个店铺
            <template v-if="filteredShops.length !== allShops.length">
              ，筛选后 {{ filteredShops.length }}
            </template>
          </span>
        </div>
        <div class="sgm-filter">
          <ElInput
            v-model="shopKeyword"
            :prefix-icon="Search"
            placeholder="搜索店铺名称"
            size="small"
            clearable
            class="sgm-filter__keyword"
          />
          <ElSelect
            v-model="shopGroupFilter"
            size="small"
            class="sgm-filter__group"
          >
            <ElOption value="all" label="全部分组" />
            <ElOption value="none" label="未分组" />
            <ElOption
              v-for="g in groups"
              :key="g.id"
              :value="String(g.id)"
              :label="g.name"
            />
          </ElSelect>
        </div>
      </header>

      <!-- 批量操作栏 -->
      <div
        class="sgm-batch"
        :class="{ 'sgm-batch--active': selectedShopKeys.length > 0 }"
      >
        <ElCheckbox
          :model-value="allFilteredSelected"
          :indeterminate="someFilteredSelected"
          :disabled="filteredShops.length === 0"
          @change="(val: boolean) => (allFilteredSelected = val)"
        >
          <span class="sgm-batch__select-label">
            <template v-if="selectedShopKeys.length > 0">
              已选 {{ selectedShopKeys.length }} 项
            </template>
            <template v-else>
              全选当前列表
            </template>
          </span>
        </ElCheckbox>

        <div class="sgm-batch__actions">
          <ElSelect
            v-model="batchTargetGroup"
            size="small"
            placeholder="移动到分组"
            class="sgm-batch__select"
            :disabled="selectedShopKeys.length === 0"
          >
            <ElOption value="" label="未分组" />
            <ElOption
              v-for="g in groups"
              :key="g.id"
              :value="String(g.id)"
              :label="g.name"
            />
          </ElSelect>
          <ElButton
            type="primary"
            size="small"
            :disabled="selectedShopKeys.length === 0"
            @click="handleBatchMove"
          >
            执行移动
          </ElButton>
          <ElButton
            size="small"
            :disabled="selectedShopKeys.length === 0"
            @click="clearSelection"
          >
            清空选择
          </ElButton>
        </div>
      </div>

      <!-- 店铺列表 -->
      <div class="sgm-shop-list">
        <div v-if="filteredShops.length === 0" class="sgm-empty">
          {{ allShops.length === 0 ? '暂无店铺数据' : '没有匹配的店铺' }}
        </div>
        <div
          v-for="s in filteredShops"
          v-else
          :key="s.shopKey"
          class="sgm-shop-row"
          :class="{ 'sgm-shop-row--checked': selectedShopKeys.includes(s.shopKey) }"
        >
          <ElCheckbox
            :model-value="selectedShopKeys.includes(s.shopKey)"
            @change="(val: boolean) => toggleSelectShop(s.shopKey, val)"
          />
          <span class="sgm-shop-row__name" :title="s.shopName">{{ s.shopName }}</span>
          <ElSelect
            :model-value="String(s.groupId || '')"
            size="small"
            class="sgm-shop-row__select"
            placeholder="未分组"
            @change="(value: string) => handleRowGroupChange(s.shopKey, value)"
          >
            <ElOption value="" label="未分组" />
            <ElOption
              v-for="g in groups"
              :key="g.id"
              :value="String(g.id)"
              :label="g.name"
            />
          </ElSelect>
        </div>
      </div>
    </section>

    <template #footer>
      <ElButton @click="visible = false">关闭</ElButton>
    </template>
  </ElDialog>
</template>

<style lang="scss" scoped>
.sgm-dialog {
  :deep(.el-dialog__body) {
    padding: 0 20px 8px;
  }
}

.sgm-section {
  padding: 16px 0;

  &--shops {
    border-top: 1px solid var(--el-border-color-lighter);
    padding-bottom: 4px;
  }

  &__head {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 12px;
    margin-bottom: 12px;
    flex-wrap: wrap;
  }

  &__title-wrap {
    display: flex;
    align-items: baseline;
    gap: 8px;
  }

  &__title {
    font-size: 14px;
    font-weight: 600;
    color: var(--el-text-color-primary);
  }

  &__count {
    font-size: 12px;
    color: var(--el-text-color-secondary);
  }
}

.sgm-create {
  display: flex;
  gap: 8px;
  align-items: center;

  &__input {
    width: 200px;
  }
}

.sgm-chips {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  min-height: 36px;
}

.sgm-chip {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  height: 30px;
  padding: 0 4px 0 12px;
  background: var(--el-fill-color-light);
  border: 1px solid var(--el-border-color-lighter);
  border-radius: 16px;
  font-size: 13px;
  transition: all 0.15s;

  &:hover {
    border-color: var(--el-color-primary-light-5);
    background: var(--el-color-primary-light-9);
  }

  &--editing {
    padding: 0 4px;
    background: var(--el-bg-color);
    border-color: var(--el-color-primary);
  }

  &__name {
    color: var(--el-text-color-primary);
    font-weight: 500;
    max-width: 160px;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }

  &__input {
    width: 140px;
    :deep(.el-input__wrapper) {
      box-shadow: none;
      background: transparent;
      padding: 0 6px;
    }
  }

  &__icon-btn {
    width: 22px;
    height: 22px;
    border: none;
    background: transparent;
    color: var(--el-text-color-secondary);
    border-radius: 50%;
    cursor: pointer;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    transition: all 0.15s;

    &:hover {
      background: var(--el-fill-color);
      color: var(--el-color-primary);
    }

    &--danger:hover {
      background: var(--el-color-danger-light-9);
      color: var(--el-color-danger);
    }

    &--ok {
      color: var(--el-color-success);

      &:hover {
        background: var(--el-color-success-light-9);
        color: var(--el-color-success);
      }
    }
  }
}

.sgm-filter {
  display: flex;
  gap: 8px;

  &__keyword {
    width: 180px;
  }

  &__group {
    width: 140px;
  }
}

.sgm-batch {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding: 8px 12px;
  border-radius: 6px;
  background: var(--el-fill-color-lighter);
  border: 1px solid transparent;
  margin-bottom: 8px;
  transition: all 0.2s;

  &--active {
    background: var(--el-color-primary-light-9);
    border-color: var(--el-color-primary-light-7);
  }

  &__select-label {
    font-size: 13px;
    color: var(--el-text-color-regular);
  }

  &__actions {
    display: flex;
    align-items: center;
    gap: 8px;
  }

  &__select {
    width: 160px;
  }
}

.sgm-shop-list {
  max-height: 360px;
  overflow-y: auto;
  border: 1px solid var(--el-border-color-lighter);
  border-radius: 6px;
}

.sgm-shop-row {
  display: grid;
  grid-template-columns: 24px 1fr 180px;
  align-items: center;
  gap: 12px;
  padding: 10px 12px;
  border-bottom: 1px solid var(--el-border-color-lighter);
  transition: background 0.15s;

  &:last-child {
    border-bottom: none;
  }

  &:hover {
    background: var(--el-fill-color-lighter);
  }

  &--checked {
    background: var(--el-color-primary-light-9);

    &:hover {
      background: var(--el-color-primary-light-8);
    }
  }

  &__name {
    font-size: 13px;
    color: var(--el-text-color-primary);
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }

  &__select {
    width: 100%;
  }
}

.sgm-empty {
  text-align: center;
  padding: 40px 0;
  color: var(--el-text-color-placeholder);
  font-size: 13px;

  &--inline {
    padding: 8px 0;
    text-align: left;
    color: var(--el-text-color-secondary);
  }
}
</style>
