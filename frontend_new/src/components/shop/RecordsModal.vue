<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Delete, WarningFilled } from '@element-plus/icons-vue'
import { getTaskHistory, deleteTask, batchDeleteTasks, type TaskHistoryItem } from '@/api/collect'
import { formatDateTime, statusLabel } from '@/utils/format'

const visible = defineModel<boolean>('visible', { default: false })
const emit = defineEmits<{ deleted: [] }>()

// ---------- 状态 ----------
const tasks = ref<TaskHistoryItem[]>([])
const loading = ref(false)
const total = ref(0)
const page = ref(1)
const pageSize = ref(20)
const expandedKeys = ref<string[]>([])
const selectedKeys = ref<string[]>([])

// ---------- 计算属性 ----------
const allSelected = computed(() =>
  tasks.value.length > 0 && tasks.value.every((t) => selectedKeys.value.includes(t.taskId)),
)

const someSelected = computed(
  () => tasks.value.some((t) => selectedKeys.value.includes(t.taskId)) && !allSelected.value,
)

const hasSelection = computed(() => selectedKeys.value.length > 0)

// ---------- 数据加载 ----------
async function load() {
  loading.value = true
  try {
    const res = await getTaskHistory({ page: page.value, pageSize: pageSize.value })
    tasks.value = res.items || []
    total.value = res.total || 0
    // 清理已不存在的选中项
    const validIds = new Set(tasks.value.map((t) => t.taskId))
    selectedKeys.value = selectedKeys.value.filter((id) => validIds.has(id))
  } catch (e) {
    console.error('加载采集记录失败:', e)
    tasks.value = []
    total.value = 0
  } finally {
    loading.value = false
  }
}

// ---------- 翻页 ----------
function handlePageChange(newPage: number) {
  page.value = newPage
  expandedKeys.value = []
  selectedKeys.value = []
  load()
}

function handleSizeChange(newSize: number) {
  pageSize.value = newSize
  page.value = 1
  expandedKeys.value = []
  selectedKeys.value = []
  load()
}

// ---------- 展开/折叠 ----------
function toggleExpand(taskId: string) {
  const idx = expandedKeys.value.indexOf(taskId)
  if (idx >= 0) {
    expandedKeys.value.splice(idx, 1)
  } else {
    expandedKeys.value.push(taskId)
  }
}

function isExpanded(taskId: string): boolean {
  return expandedKeys.value.includes(taskId)
}

// ---------- 勾选 ----------
function toggleSelect(taskId: string) {
  const idx = selectedKeys.value.indexOf(taskId)
  if (idx >= 0) {
    selectedKeys.value.splice(idx, 1)
  } else {
    selectedKeys.value.push(taskId)
  }
}

function toggleSelectAll() {
  if (allSelected.value) {
    selectedKeys.value = []
  } else {
    selectedKeys.value = tasks.value.map((t) => t.taskId)
  }
}

function clearSelection() {
  selectedKeys.value = []
}

// ---------- 删除 ----------
async function handleDelete(task: TaskHistoryItem) {
  try {
    await ElMessageBox.confirm(
      `确定删除 ${task.createdAt ? formatDateTime(task.createdAt) + ' 的' : ''}采集记录？\n`
        + `包含 ${task.shopCount} 个店铺、${task.totalItems} 件商品的数据，该操作不可撤销。`,
      '删除采集记录',
      {
        type: 'warning',
        confirmButtonText: '删除',
        cancelButtonText: '取消',
        confirmButtonClass: 'el-button--danger',
      },
    )
    await deleteTask(task.taskId)
    ElMessage.success('已删除')
    emit('deleted')
    selectedKeys.value = selectedKeys.value.filter((id) => id !== task.taskId)
    await load()
  } catch {
    /* 取消 */
  }
}

async function handleBatchDelete() {
  if (selectedKeys.value.length === 0) return
  try {
    await ElMessageBox.confirm(
      `确定删除选中的 ${selectedKeys.value.length} 条采集记录？\n`
        + `对应店铺的快照和商品数据将一并删除，该操作不可撤销。`,
      '批量删除采集记录',
      {
        type: 'warning',
        confirmButtonText: '删除',
        cancelButtonText: '取消',
        confirmButtonClass: 'el-button--danger',
      },
    )
    await batchDeleteTasks(selectedKeys.value)
    ElMessage.success(`已删除 ${selectedKeys.value.length} 条记录`)
    emit('deleted')
    selectedKeys.value = []
    // 如果当前页记录被删光了，回到上一页
    if (tasks.value.length === 0 && page.value > 1) {
      page.value--
    }
    await load()
  } catch {
    /* 取消 */
  }
}

// ---------- 状态样式 ----------
function statusType(status: string): 'success' | 'danger' | 'warning' | 'info' {
  if (status === 'success' || status === 'completed') return 'success'
  if (status === 'failed') return 'danger'
  return 'info'
}

// ---------- 生命周期 ----------
onMounted(() => {
  if (visible.value) load()
})

watch(visible, (val) => {
  if (val) {
    page.value = 1
    selectedKeys.value = []
    expandedKeys.value = []
    load()
  }
})
</script>

<template>
  <ElDrawer
    v-model="visible"
    title="采集记录"
    size="560px"
    @open="load"
  >
    <div class="records-wrap" v-loading="loading">
      <!-- 批量操作栏 -->
      <div
        class="records-batch"
        :class="{ 'records-batch--active': hasSelection }"
        v-if="tasks.length > 0"
      >
        <ElCheckbox
          :model-value="allSelected"
          :indeterminate="someSelected"
          :disabled="tasks.length === 0"
          @change="toggleSelectAll"
        >
          <span class="records-batch__label">
            <template v-if="hasSelection">
              已选 {{ selectedKeys.length }} 项 / {{ total }} 条
            </template>
            <template v-else>
              共 {{ total }} 条记录
            </template>
          </span>
        </ElCheckbox>

        <div class="records-batch__actions" v-if="hasSelection">
          <ElButton
            type="danger"
            size="small"
            :icon="Delete"
            @click="handleBatchDelete"
          >
            删除 ({{ selectedKeys.length }})
          </ElButton>
          <ElButton size="small" @click="clearSelection">取消选择</ElButton>
        </div>
      </div>

      <!-- 空状态 -->
      <div v-if="tasks.length === 0 && !loading" class="records-empty">
        <ElIcon :size="48" color="#d9d9d9"><WarningFilled /></ElIcon>
        <p>暂无采集记录</p>
      </div>

      <!-- 记录列表 -->
      <div v-else class="records-list">
        <div
          v-for="task in tasks"
          :key="task.taskId"
          class="record-card"
          :class="{
            'record-card--selected': selectedKeys.includes(task.taskId),
            'record-card--expanded': isExpanded(task.taskId),
          }"
        >
          <!-- 概要行 -->
          <div class="record-card__summary">
            <ElCheckbox
              :model-value="selectedKeys.includes(task.taskId)"
              class="record-card__check"
              @change="() => toggleSelect(task.taskId)"
            />
            <div
              class="record-card__main"
              @click="toggleExpand(task.taskId)"
            >
              <div class="record-card__head">
                <ElTag
                  :type="statusType(task.status)"
                  size="small"
                  effect="plain"
                  class="record-card__tag"
                >
                  {{ statusLabel(task.status) }}
                </ElTag>
                <span class="record-card__time">
                  {{ formatDateTime(task.createdAt) }}
                </span>
                <span
                  class="record-card__expand-icon"
                  :class="{ 'record-card__expand-icon--open': isExpanded(task.taskId) }"
                >
                  ▶
                </span>
              </div>
              <div class="record-card__meta">
                <span class="record-card__stat">
                  <strong>{{ task.shopCount }}</strong> 个店铺
                </span>
                <span class="record-card__dot">·</span>
                <span class="record-card__stat">
                  <strong>{{ task.totalItems }}</strong> 件商品
                </span>
              </div>
            </div>

            <ElButton
              size="small"
              text
              type="danger"
              :icon="Delete"
              class="record-card__del"
              @click="handleDelete(task)"
            />
          </div>

          <!-- 展开详情 -->
          <div
            v-if="isExpanded(task.taskId)"
            class="record-card__detail"
          >
            <div
              v-if="task.shops.length === 0"
              class="record-card__detail-empty"
            >
              无店铺详情
            </div>
            <div
              v-for="shop in task.shops"
              :key="shop.shopName"
              class="record-card__shop-row"
            >
              <span class="record-card__shop-name" :title="shop.shopName">
                {{ shop.shopName }}
              </span>
              <span class="record-card__shop-count">
                {{ shop.itemCount }} 件
              </span>
            </div>
          </div>
        </div>
      </div>

      <!-- 分页 -->
      <div class="records-pagination" v-if="total > pageSize">
        <ElPagination
          :current-page="page"
          :page-size="pageSize"
          :total="total"
          :page-sizes="[10, 20, 50]"
          layout="total, sizes, prev, pager, next"
          @current-change="handlePageChange"
          @size-change="handleSizeChange"
        />
      </div>
    </div>
  </ElDrawer>
</template>

<style lang="scss" scoped>
.records-wrap {
  display: flex;
  flex-direction: column;
  gap: 12px;
  min-height: 200px;
}

.records-empty {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 80px 0;
  gap: 12px;
  color: var(--el-text-color-placeholder);
  font-size: 14px;
}

// ---------- 批量操作栏 ----------
.records-batch {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding: 8px 12px;
  border-radius: 6px;
  background: var(--el-fill-color-lighter);
  border: 1px solid transparent;
  transition: all 0.2s;
  flex-shrink: 0;

  &--active {
    background: var(--el-color-danger-light-9);
    border-color: var(--el-color-danger-light-7);
  }

  &__label {
    font-size: 13px;
    color: var(--el-text-color-regular);
  }

  &__actions {
    display: flex;
    align-items: center;
    gap: 8px;
  }
}

// ---------- 记录卡片 ----------
.records-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
  flex: 1;
}

.record-card {
  background: #fff;
  border: 1px solid var(--el-border-color-lighter);
  border-radius: 8px;
  overflow: hidden;
  transition: all 0.15s;

  &:hover {
    border-color: var(--el-color-primary-light-7);
    box-shadow: 0 2px 8px rgba(0, 0, 0, 0.04);

    .record-card__del {
      opacity: 1;
    }
  }

  &--selected {
    background: var(--el-color-primary-light-9);
    border-color: var(--el-color-primary-light-7);
  }

  &--expanded {
    border-color: var(--el-border-color);
  }

  // 概要行
  &__summary {
    display: flex;
    align-items: center;
    gap: 8px;
    padding: 12px 12px;
    cursor: default;
  }

  &__check {
    flex-shrink: 0;
  }

  &__main {
    flex: 1;
    min-width: 0;
    cursor: pointer;
  }

  &__head {
    display: flex;
    align-items: center;
    gap: 8px;
  }

  &__tag {
    flex-shrink: 0;
  }

  &__time {
    font-size: 12px;
    color: var(--el-text-color-secondary);
  }

  &__expand-icon {
    font-size: 10px;
    color: var(--el-text-color-placeholder);
    margin-left: auto;
    transition: transform 0.2s;

    &--open {
      transform: rotate(90deg);
    }
  }

  &__meta {
    display: flex;
    align-items: center;
    gap: 6px;
    margin-top: 4px;
    font-size: 12px;
    color: var(--el-text-color-secondary);

    strong {
      color: var(--el-text-color-primary);
      font-weight: 600;
    }
  }

  &__dot {
    color: var(--el-border-color);
  }

  &__stat {
    font-size: 12px;
  }

  &__del {
    flex-shrink: 0;
    opacity: 0.3;
    transition: opacity 0.15s;
  }

  // 展开详情
  &__detail {
    border-top: 1px solid var(--el-border-color-lighter);
    padding: 4px 0 4px 42px;
    background: var(--el-fill-color-lighter);
  }

  &__detail-empty {
    padding: 16px 12px;
    color: var(--el-text-color-placeholder);
    font-size: 12px;
    text-align: center;
  }

  &__shop-row {
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding: 8px 12px;
    font-size: 13px;
    line-height: 1.4;
    border-bottom: 1px solid var(--el-border-color-light);

    &:last-child {
      border-bottom: none;
    }
  }

  &__shop-name {
    flex: 1;
    min-width: 0;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
    color: var(--el-text-color-regular);
  }

  &__shop-count {
    flex-shrink: 0;
    font-weight: 600;
    color: var(--el-color-primary);
    margin-left: 12px;
  }
}

// ---------- 分页 ----------
.records-pagination {
  display: flex;
  justify-content: center;
  padding: 8px 0 4px;
  flex-shrink: 0;
}
</style>