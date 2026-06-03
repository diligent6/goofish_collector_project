<script setup lang="ts">
import { computed, ref } from 'vue'
import { Delete, Edit, Plus, Refresh, Search, Setting } from '@element-plus/icons-vue'
import { ElMessage, ElMessageBox, type FormInstance, type FormRules } from 'element-plus'
import { useAnalysisStore } from '@/stores/analysis'
import { useCollectStore } from '@/stores/collect'
import { formatDateTime, statusLabel } from '@/utils/format'
import ShopGroupManager from './ShopGroupManager.vue'

const store = useAnalysisStore()
const collectStore = useCollectStore()
const emit = defineEmits<{ rename: [shopKey: string, current: string] }>()
const groupManagerVisible = ref(false)

// 添加店铺对话框
const addDialogVisible = ref(false)
const addForm = ref({ url: '', note: '' })
const addFormRef = ref<FormInstance>()
const addRules: FormRules = {
  url: [
    { required: true, message: '链接必填', trigger: 'blur' },
    {
      pattern: /^https?:\/\/(www\.)?goofish\.com\/(shop|personal)\b/i,
      message: '必须是闲鱼店铺链接',
      trigger: 'blur',
    },
  ],
}

function openAddDialog() {
  addForm.value = { url: '', note: '' }
  addDialogVisible.value = true
}

async function submitAdd() {
  if (!addFormRef.value) return
  try {
    await addFormRef.value.validate()
  } catch {
    return
  }
  try {
    await collectStore.addShop(addForm.value)
    addDialogVisible.value = false
  } catch (error: any) {
    ElMessage.error(error.message || '添加失败')
  }
}

// 触发采集（直接使用店铺 URL，不依赖采集链接管理）
async function handleCollect(shopKey: string) {
  try {
    const { runBatchShopCollect, getCollectTask } = await import('@/api/collect')
    const result = await runBatchShopCollect([shopKey])
    if (result.collected > 0) {
      ElMessage.success('采集已启动')
      // 轮询任务，完成后自动切到"本次采集"
      const taskId = result.task_ids?.[0]
      if (taskId) pollCollectUntilDone(taskId)
    } else {
      ElMessage.info('店铺已在采集队列中')
    }
  } catch (e: any) {
    ElMessage.error(e.message || '采集启动失败')
  }
}

/** 轮询采集任务，成功后自动切换到"本次采集"筛选 */
async function pollCollectUntilDone(taskId: string) {
  const { getCollectTask } = await import('@/api/collect')
  const poll = async () => {
    try {
      const task = await getCollectTask(taskId)
      if (task.status === 'success') {
        store.collectStatusFilter = 'current'
        await store.load(true)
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

async function handleDelete(shopKey: string, shopName: string) {
  try {
    await ElMessageBox.confirm(
      `确定删除店铺「${shopName}」？该操作不可撤销。`,
      '删除店铺',
      { type: 'warning', confirmButtonText: '删除', cancelButtonText: '取消' },
    )
    await store.removeShop(shopKey)
  } catch {
    /* 取消 */
  }
}

const shops = computed(() => store.shops)
const groupOptions = computed(() => store.groups)

function statusKind(s?: string | null) {
  if (s === 'completed') return 'success'
  if (s === 'empty' || s === 'page_not_ready') return 'warn'
  if (s === 'account_banned' || s === 'antiscrap_degraded') return 'danger'
  return 'default'
}
</script>

<template>
  <div class="panel">
    <header class="panel__head">
      <span class="panel__title">店铺列表</span>
      <div class="panel__head-actions">
        <button class="panel__manage" title="店铺分组管理" @click="groupManagerVisible = true">
          <ElIcon><Setting /></ElIcon>
          <span>分组</span>
        </button>
        <span class="panel__count">{{ shops.length }}</span>
      </div>
    </header>

    <div class="panel__filter">
      <ElInput
        v-model="store.keyword"
        :prefix-icon="Search"
        placeholder="搜索店铺 / 分组"
        clearable
        size="small"
      />
      <ElSelect v-model="store.groupFilter" size="small" class="panel__group">
        <ElOption value="all" label="全部分组" />
        <ElOption v-for="g in store.groups" :key="g.id" :value="g.id" :label="g.name" />
      </ElSelect>
      <ElSelect v-model="store.collectStatusFilter" size="small" class="panel__group">
        <ElOption value="all" label="全部采集状态" />
        <ElOption value="current" label="本次采集" />
        <ElOption value="collected" label="已采集" />
      </ElSelect>
      <ElSelect v-model="store.shopSortBy" size="small" class="panel__group">
        <ElOption value="wantDelta" label="按想要增量" />
        <ElOption value="viewDelta" label="按浏览增量" />
        <ElOption value="totalWant" label="按想要总数" />
        <ElOption value="totalView" label="按浏览总数" />
        <ElOption value="lastScanAt" label="最新采集时间" />
      </ElSelect>
    </div>

    <div class="panel__body">
      <div v-if="shops.length === 0" class="panel__empty">无匹配店铺</div>
      <div
        v-for="s in shops"
        :key="s.shopKey"
        class="shop-row"
        :class="{ active: s.shopKey === store.selectedShopKey }"
        @click="store.selectShop(s.shopKey)"
      >
        <div class="shop-row__top">
          <span class="shop-row__name" :title="s.shopName">{{ s.shopName }}</span>
          <div class="shop-row__actions">
            <button
              class="shop-row__edit"
              title="重命名"
              @click.stop="emit('rename', s.shopKey, s.shopName)"
            >
              <ElIcon><Edit /></ElIcon>
            </button>
            <button
              class="shop-row__edit"
              title="重新采集"
              @click.stop="handleCollect(s.shopKey)"
            >
              <ElIcon><Refresh /></ElIcon>
            </button>
            <button
              class="shop-row__edit shop-row__edit--danger"
              title="删除"
              @click.stop="handleDelete(s.shopKey, s.shopName)"
            >
              <ElIcon><Delete /></ElIcon>
            </button>
          </div>
        </div>
        <div class="shop-row__meta">
          <span class="status-chip" :class="`status-chip--${statusKind(s.lastScanStatus)}`">
            {{ statusLabel(s.lastScanStatus) }}
          </span>
          <span class="shop-row__count">{{ s.itemCount }} 件商品</span>
          <span class="shop-row__time">{{ formatDateTime(s.lastScanAt) }}</span>
        </div>
        <div class="shop-row__group" @click.stop>
          <span class="shop-row__group-label">分组</span>
          <ElSelect
            :model-value="String(s.groupId || '')"
            size="small"
            class="shop-row__group-select"
            placeholder="未分组"
            @change="(value: string) => store.assignShopGroup(s.shopKey, value)"
          >
            <ElOption
              v-for="group in groupOptions"
              :key="group.id"
              :label="group.name"
              :value="String(group.id)"
            />
          </ElSelect>
        </div>
      </div>
    </div>
    <div class="panel__footer">
      <button class="panel__add-btn" @click="openAddDialog">
        <ElIcon><Plus /></ElIcon>
        <span>添加店铺</span>
      </button>
    </div>
    <ShopGroupManager v-model="groupManagerVisible" />

    <!-- 添加店铺对话框 -->
    <ElDialog v-model="addDialogVisible" title="添加店铺" width="420px">
      <ElForm ref="addFormRef" :model="addForm" :rules="addRules" label-position="top">
        <ElFormItem label="店铺链接" prop="url" required>
          <ElInput
            v-model="addForm.url"
            placeholder="https://www.goofish.com/shop?userId=..."
          />
        </ElFormItem>
        <ElFormItem label="备注">
          <ElInput
            v-model="addForm.note"
            type="textarea"
            rows="2"
            placeholder="可选"
          />
        </ElFormItem>
      </ElForm>
      <template #footer>
        <ElButton @click="addDialogVisible = false">取消</ElButton>
        <ElButton type="primary" @click="submitAdd">保存</ElButton>
      </template>
    </ElDialog>
  </div>
</template>

<style lang="scss" scoped>
.panel {
  display: flex;
  flex-direction: column;
  height: 100%;
  background: var(--app-surface);
  border: 1px solid var(--app-border);
  border-radius: var(--radius);
  overflow: hidden;

  &__head {
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding: 12px 14px 10px;
    border-bottom: 1px solid var(--app-border);
  }

  &__title {
    font-size: 13px;
    font-weight: 700;
    color: var(--text-primary);
  }

  &__count {
    font-size: 11px;
    background: var(--app-surface);
    color: var(--text-secondary);
    padding: 3px 9px;
    border-radius: 10px;
    font-weight: 600;
    border: 1px solid var(--app-border);
  }

  &__head-actions {
    display: flex;
    align-items: center;
    gap: 8px;
  }

  &__manage {
    display: inline-flex;
    align-items: center;
    gap: 4px;
    height: 24px;
    padding: 0 7px;
    border-radius: 5px;
    border: 1px solid var(--app-border);
    background: var(--app-surface);
    color: var(--text-secondary);
    cursor: pointer;
    font-size: 11px;
    line-height: 1;

    &:hover {
      color: var(--primary);
      border-color: var(--primary);
      background: var(--primary-soft);
    }
  }

  &__filter {
    display: flex;
    flex-direction: column;
    gap: 6px;
    padding: 8px 10px;
    border-bottom: 1px solid var(--app-border);
  }

  &__group {
    width: 100%;
  }

  &__body {
    flex: 1;
    overflow-y: auto;
  }

  &__footer {
    padding: 10px;
    border-top: 1px solid var(--app-border);
  }

  &__add-btn {
    display: flex;
    align-items: center;
    justify-content: center;
    gap: 6px;
    width: 100%;
    height: 36px;
    border: 1px dashed var(--app-border);
    border-radius: 6px;
    background: var(--app-surface);
    color: var(--text-secondary);
    cursor: pointer;
    font-size: 13px;
    transition: all 0.2s;

    &:hover {
      color: var(--primary);
      border-color: var(--primary);
      background: var(--primary-soft);
    }
  }

  &__empty {
    padding: 30px;
    text-align: center;
    color: var(--text-muted);
    font-size: 12px;
  }
}

.shop-row {
  padding: 10px 12px;
  border-bottom: 1px solid var(--app-border-light);
  cursor: pointer;
  transition: background 0.15s;
  border-left: 3px solid transparent;

  &:hover {
    background: var(--app-surface-hover);
  }

  &.active {
    background: var(--primary-soft);
    border-left-color: var(--primary);
  }

  &__top {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 6px;
  }

  &__name {
    font-size: 13px;
    font-weight: 600;
    color: var(--text-primary);
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }

  &__edit {
    flex-shrink: 0;
    background: none;
    border: none;
    cursor: pointer;
    padding: 2px 4px;
    border-radius: 4px;
    color: var(--text-muted);
    opacity: 0;
    transition: opacity 0.15s;

    &:hover {
      background: var(--app-surface-hover);
      color: var(--primary);
    }

    &--danger:hover {
      color: var(--danger);
      background: var(--danger-soft);
    }
  }

  &__actions {
    display: flex;
    gap: 4px;
  }

  &:hover &__edit,
  &.active &__edit {
    opacity: 1;
  }

  &__meta {
    display: flex;
    align-items: center;
    gap: 6px;
    margin-top: 6px;
    font-size: 11px;
    color: var(--text-muted);
  }

  &__count {
    font-size: 11px;
  }

  &__time {
    margin-left: auto;
    font-size: 10px;
  }

  &__group {
    display: grid;
    grid-template-columns: 32px minmax(0, 1fr);
    align-items: center;
    gap: 6px;
    margin-top: 8px;
  }

  &__group-label {
    font-size: 11px;
    color: var(--text-muted);
  }

  &__group-select {
    width: 100%;
  }
}

.status-chip {
  font-size: 10px;
  font-weight: 600;
  padding: 1px 7px;
  border-radius: 10px;

  &--success {
    background: var(--success-soft);
    color: var(--success);
  }
  &--warn {
    background: var(--warning-soft);
    color: var(--warning);
  }
  &--danger {
    background: var(--danger-soft);
    color: var(--danger);
  }
  &--default {
    background: var(--app-surface);
    color: var(--text-secondary);
    border: 1px solid var(--app-border);
  }
}
</style>
