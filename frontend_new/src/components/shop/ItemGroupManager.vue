<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { ElMessage } from 'element-plus'
import { fetchItemGroups, saveItemGroups } from '@/api/item-groups'
import type { GroupConfig } from '@/api/types'
import type { ItemAnalyticsRow } from '@/api/types'

const props = defineProps<{
  items: ItemAnalyticsRow[]
}>()

const emit = defineEmits<{
  saved: [config: GroupConfig]
}>()

const visible = defineModel<boolean>({ default: false })

// --- 分组管理 ---
const config = ref<GroupConfig>({ groups: [], assignments: {} })
const newName = ref('')
const editingGroupId = ref<string | null>(null)
const editingName = ref('')
const loading = ref(false)

// --- 商品分配状态（本地可修改）---
// itemId -> groupId（空字符串 = 未分组）
const localAssignments = ref<Record<string, string>>({})

// --- 批量操作 ---
const selectedItemIds = ref<Set<string>>(new Set())
const batchGroupId = ref<string>('')

const allChecked = computed(() =>
  props.items.length > 0 && selectedItemIds.value.size === props.items.length
)
const selectedCount = computed(() => selectedItemIds.value.size)

// 初始化本地分组分配
function initAssignments() {
  const assigns: Record<string, string> = {}
  for (const item of props.items) {
    // 用 items 自带的 groupId（数字）匹配 config 中的分组（字符串 id）
    if (item.groupId != null && item.groupId > 0) {
      const group = config.value.groups.find((g) => parseInt(g.id) === item.groupId)
      assigns[item.itemId] = group ? group.id : ''
    } else {
      assigns[item.itemId] = ''
    }
  }
  localAssignments.value = assigns
  selectedItemIds.value = new Set()
  batchGroupId.value = ''
}

async function load() {
  loading.value = true
  try {
    config.value = await fetchItemGroups()
    initAssignments()
  } finally {
    loading.value = false
  }
}

// ========== 分组 CRUD ==========

function createGroup() {
  const name = newName.value.trim()
  if (!name) return
  if (config.value.groups.some((g) => g.name === name)) {
    ElMessage.warning('分组名已存在')
    return
  }
  config.value.groups.push({ id: `g_${Date.now()}`, name })
  newName.value = ''
}

function startEdit(groupId: string) {
  const group = config.value.groups.find((g) => g.id === groupId)
  if (group) {
    editingGroupId.value = groupId
    editingName.value = group.name
  }
}

function confirmRename(groupId: string) {
  const name = editingName.value.trim()
  if (!name) {
    editingGroupId.value = null
    return
  }
  const group = config.value.groups.find((g) => g.id === groupId)
  if (group) {
    if (config.value.groups.some((g) => g.name === name && g.id !== groupId)) {
      ElMessage.warning('分组名已存在')
      return
    }
    group.name = name
  }
  editingGroupId.value = null
}

function removeGroup(id: string) {
  config.value.groups = config.value.groups.filter((g) => g.id !== id)
  // 将该分组下所有商品的分配清空
  for (const itemId of Object.keys(localAssignments.value)) {
    if (localAssignments.value[itemId] === id) {
      localAssignments.value[itemId] = ''
    }
  }
}

// ========== 逐一分组 ==========

function assignItem(itemId: string, groupId: string) {
  localAssignments.value[itemId] = groupId
}

// ========== 批量分组 ==========

function toggleAll() {
  if (allChecked.value) {
    selectedItemIds.value = new Set()
  } else {
    selectedItemIds.value = new Set(props.items.map((i) => i.itemId))
  }
}

function toggleItem(itemId: string) {
  const next = new Set(selectedItemIds.value)
  if (next.has(itemId)) next.delete(itemId)
  else next.add(itemId)
  selectedItemIds.value = next
}

function batchAssign() {
  if (selectedItemIds.value.size === 0) {
    ElMessage.warning('请先选择商品')
    return
  }
  if (!batchGroupId.value) {
    ElMessage.warning('请选择要设置的分组')
    return
  }
  for (const itemId of selectedItemIds.value) {
    localAssignments.value[itemId] = batchGroupId.value
  }
  ElMessage.success(`已将 ${selectedItemIds.value.size} 件商品设置为所选分组`)
}

// ========== 保存 ==========

async function save() {
  loading.value = true
  try {
    // 从 localAssignments 构建 assignments
    const assignments: Record<string, string> = {}
    for (const [itemId, gid] of Object.entries(localAssignments.value)) {
      if (gid) {
        assignments[itemId] = gid
      }
    }

    const result = await saveItemGroups({
      groups: config.value.groups,
      assignments,
    })
    emit('saved', result)
    visible.value = false
    ElMessage.success('分组已保存')
  } catch {
    ElMessage.error('保存失败，请重试')
  } finally {
    loading.value = false
  }
}

onMounted(() => {
  if (visible.value) load()
})

watch(visible, (v) => {
  if (v) load()
})
</script>

<template>
  <ElDialog v-model="visible" title="分组管理" width="620px" @open="load">
    <div v-loading="loading" class="group-manager">
      <!-- ====== 分组列表 ====== -->
      <div class="group-section">
        <h4 class="group-section__title">分组列表</h4>

        <div v-for="g in config.groups" :key="g.id" class="group-row">
          <!-- 编辑模式 -->
          <template v-if="editingGroupId === g.id">
            <ElInput
              v-model="editingName"
              size="small"
              style="flex:1; margin-right:8px;"
              maxlength="20"
              @keyup.enter="confirmRename(g.id)"
              @blur="confirmRename(g.id)"
              ref="editInputRef"
            />
          </template>
          <!-- 查看模式：点击名称进入编辑 -->
          <template v-else>
            <span class="group-name" @click="startEdit(g.id)">{{ g.name }}</span>
          </template>

          <ElButton size="small" text @click="startEdit(g.id)" style="margin-left:auto;">编辑</ElButton>
          <ElButton size="small" type="danger" text @click="removeGroup(g.id)">删除</ElButton>
        </div>

        <div v-if="config.groups.length === 0" class="empty-hint">暂无分组，请在下方创建</div>
      </div>

      <!-- 新建分组 -->
      <div class="group-create">
        <ElInput v-model="newName" placeholder="新分组名称" size="small" maxlength="20" @keyup.enter="createGroup">
          <template #append>
            <ElButton @click="createGroup" size="small">＋添加</ElButton>
          </template>
        </ElInput>
      </div>

      <ElDivider />

      <!-- ====== 商品分组分配 ====== -->
      <div class="group-section">
        <h4 class="group-section__title">商品分组分配</h4>

        <!-- 批量操作工具栏 -->
        <div class="batch-toolbar">
          <ElCheckbox :model-value="allChecked" :indeterminate="selectedCount > 0 && !allChecked" @change="toggleAll">
            全选
          </ElCheckbox>
          <span class="batch-info">已选 {{ selectedCount }} 件</span>
          <ElSelect v-model="batchGroupId" placeholder="选择分组" clearable size="small" style="width:140px;">
            <ElOption v-for="g in config.groups" :key="g.id" :label="g.name" :value="g.id" />
          </ElSelect>
          <ElButton size="small" type="primary" :disabled="selectedCount === 0 || !batchGroupId" @click="batchAssign">
            批量设置
          </ElButton>
        </div>

        <!-- 商品列表 -->
        <div class="item-list">
          <div v-for="item in props.items" :key="item.itemId" class="item-row">
            <ElCheckbox
              :model-value="selectedItemIds.has(item.itemId)"
              @change="toggleItem(item.itemId)"
              style="margin-right:8px;"
            />
            <span class="item-title" :title="item.title || item.itemUrl">
              {{ item.title || item.itemUrl }}
            </span>
            <ElSelect
              :model-value="localAssignments[item.itemId] ?? ''"
              placeholder="未分组"
              clearable
              size="small"
              style="width:150px; flex-shrink:0;"
              @update:model-value="(val: string | number) => assignItem(item.itemId, String(val || ''))"
            >
              <ElOption v-for="g in config.groups" :key="g.id" :label="g.name" :value="g.id" />
            </ElSelect>
          </div>
          <div v-if="props.items.length === 0" class="empty-hint">暂无商品数据</div>
        </div>
      </div>
    </div>

    <template #footer>
      <ElButton @click="visible = false">取消</ElButton>
      <ElButton type="primary" :loading="loading" @click="save">保存</ElButton>
    </template>
  </ElDialog>
</template>

<style scoped>
.group-manager {
  font-size: 13px;
}

.group-section {
  margin-bottom: 12px;

  &__title {
    font-size: 14px;
    font-weight: 600;
    margin: 0 0 8px;
  }
}

.group-row {
  display: flex;
  align-items: center;
  padding: 6px 0;
  border-bottom: 1px solid var(--el-border-color-lighter);
  gap: 4px;

  .group-name {
    flex: 1;
    cursor: pointer;
    padding: 2px 4px;
    border-radius: 2px;
    transition: background 0.15s;

    &:hover {
      background: var(--el-fill-color-light);
    }
  }
}

.group-create {
  margin-bottom: 4px;
}

.empty-hint {
  color: var(--el-text-color-placeholder);
  font-size: 13px;
  padding: 12px 0;
  text-align: center;
}

/* ---- 批量工具栏 ---- */
.batch-toolbar {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px 0;
  margin-bottom: 4px;
  flex-wrap: wrap;
}

.batch-info {
  color: var(--el-text-color-secondary);
  font-size: 12px;
  margin-right: 4px;
}

/* ---- 商品行 ---- */
.item-list {
  max-height: 360px;
  overflow-y: auto;
  border: 1px solid var(--el-border-color-lighter);
  border-radius: 4px;
  padding: 4px 8px;
}

.item-row {
  display: flex;
  align-items: center;
  padding: 6px 0;
  border-bottom: 1px solid var(--el-border-color-lighter);

  &:last-child {
    border-bottom: none;
  }
}

.item-title {
  flex: 1;
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  margin-right: 8px;
  font-size: 13px;
}
</style>