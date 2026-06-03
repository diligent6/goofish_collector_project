<script setup lang="ts">
import { computed, reactive, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  CopyDocument,
  Delete,
  Edit,
  Link as LinkIcon,
  Plus,
  Refresh,
  Search,
  Upload,
  VideoPlay,
} from '@element-plus/icons-vue'
import { useCollectStore } from '@/stores/collect'
import { copyToClipboard } from '@/utils/clipboard'
import { formatDateTime, statusLabel } from '@/utils/format'
import type { ShopLink } from '@/api/types'

const props = defineProps<{
  links: ShopLink[]
}>()

const emit = defineEmits<{
  collect: [id: string]
  'batch-run': [ids: string[]]
}>()

const store = useCollectStore()

const keyword = ref('')
const selectedIds = ref<string[]>([])

const showAdd = ref(false)
const addForm = reactive({ url: '', note: '' })

const showBatchAdd = ref(false)
const batchAddText = ref('')

const showEdit = ref(false)
const editForm = reactive<{ id: string; url: string; note: string }>({
  id: '',
  url: '',
  note: '',
})

const filteredLinks = computed(() => {
  const kw = keyword.value.trim().toLowerCase()
  if (!kw) return props.links
  return props.links.filter(
    (l) => l.url.toLowerCase().includes(kw) || (l.note || '').toLowerCase().includes(kw),
  )
})

const allFilteredSelected = computed({
  get: () =>
    filteredLinks.value.length > 0 &&
    filteredLinks.value.every((l) => selectedIds.value.includes(l.id)),
  set: (val: boolean) => {
    if (val) {
      const set = new Set(selectedIds.value)
      filteredLinks.value.forEach((l) => set.add(l.id))
      selectedIds.value = Array.from(set)
    } else {
      const filteredSet = new Set(filteredLinks.value.map((l) => l.id))
      selectedIds.value = selectedIds.value.filter((id) => !filteredSet.has(id))
    }
  },
})

const someFilteredSelected = computed(
  () =>
    filteredLinks.value.some((l) => selectedIds.value.includes(l.id)) &&
    !allFilteredSelected.value,
)

function isRunning(id: string): boolean {
  const t = store.runningTasks[id]
  return !!t && (t.status === 'running' || t.status === 'queued')
}

function toggleSelect(id: string, checked: boolean) {
  if (checked) {
    if (!selectedIds.value.includes(id)) selectedIds.value = [...selectedIds.value, id]
  } else {
    selectedIds.value = selectedIds.value.filter((x) => x !== id)
  }
}

function clearSelection() {
  selectedIds.value = []
}

async function handleRefresh() {
  await store.loadShops()
  ElMessage.success('已刷新')
}

async function handleAdd() {
  const url = addForm.url.trim()
  if (!url) return
  await store.addShop({ url, note: addForm.note.trim() || undefined })
  showAdd.value = false
  addForm.url = ''
  addForm.note = ''
}

async function handleBatchAdd() {
  const urls = batchAddText.value
    .split('\n')
    .map((s) => s.trim())
    .filter(Boolean)
  if (!urls.length) return
  let ok = 0
  let fail = 0
  for (const url of urls) {
    try {
      await store.addShop({ url })
      ok++
    } catch {
      fail++
    }
  }
  showBatchAdd.value = false
  batchAddText.value = ''
  if (fail === 0) ElMessage.success(`已添加 ${ok} 个链接`)
  else ElMessage.warning(`成功 ${ok} 个，失败 ${fail} 个`)
}

function startEdit(link: ShopLink) {
  editForm.id = link.id
  editForm.url = link.url
  editForm.note = link.note || ''
  showEdit.value = true
}

async function handleEdit() {
  const url = editForm.url.trim()
  if (!url) return
  await store.editShop(editForm.id, { url, note: editForm.note.trim() })
  showEdit.value = false
}

async function handleDelete(link: ShopLink) {
  try {
    await ElMessageBox.confirm(`确定删除链接？\n${link.url}`, '删除采集链接', {
      type: 'warning',
      confirmButtonText: '删除',
      cancelButtonText: '取消',
    })
    await store.removeShop(link.id)
    selectedIds.value = selectedIds.value.filter((id) => id !== link.id)
  } catch {
    /* cancel */
  }
}

async function handleCopy(url: string) {
  const ok = await copyToClipboard(url)
  if (ok) ElMessage.success('已复制')
  else ElMessage.error('复制失败')
}

function handleBatchCollect() {
  if (selectedIds.value.length === 0) return
  emit('batch-run', selectedIds.value)
  selectedIds.value = []
}

function handleCollect(id: string) {
  emit('collect', id)
}

function handleImportClick() {
  const input = document.createElement('input')
  input.type = 'file'
  input.accept = '.xlsx,.xls'
  input.onchange = async () => {
    const file = input.files?.[0]
    if (!file) return
    try {
      await store.importShopsExcel(file)
    } catch (e: any) {
      ElMessage.error(e.message || '导入失败')
    }
  }
  input.click()
}
</script>

<template>
  <div class="link-manager">
    <!-- 工具栏 -->
    <div class="link-manager__toolbar">
      <div class="link-manager__actions-group">
        <ElButton type="primary" :icon="Plus" @click="showAdd = true">添加链接</ElButton>
        <ElButton :icon="Upload" @click="handleImportClick">导入 Excel</ElButton>
        <ElButton @click="showBatchAdd = true">批量添加</ElButton>
      </div>
      <ElButton :icon="Refresh" circle title="刷新列表" @click="handleRefresh" />
    </div>

    <ElInput
      v-model="keyword"
      :prefix-icon="Search"
      placeholder="搜索 URL 或备注"
      clearable
      class="link-manager__search"
    />

    <!-- 批量操作栏：仅有选中时高亮 -->
    <div
      class="link-manager__batch"
      :class="{ 'link-manager__batch--active': selectedIds.length > 0 }"
    >
      <ElCheckbox
        :model-value="allFilteredSelected"
        :indeterminate="someFilteredSelected"
        :disabled="filteredLinks.length === 0"
        @change="(val: boolean) => (allFilteredSelected = val)"
      >
        <span class="link-manager__batch-label">
          <template v-if="selectedIds.length > 0">已选 {{ selectedIds.length }} 项</template>
          <template v-else>
            共 {{ filteredLinks.length }} 个链接<template v-if="keyword">（已过滤）</template>
          </template>
        </span>
      </ElCheckbox>

      <div v-if="selectedIds.length > 0" class="link-manager__batch-actions">
        <ElButton
          type="primary"
          size="small"
          :icon="VideoPlay"
          @click="handleBatchCollect"
        >
          批量采集 ({{ selectedIds.length }})
        </ElButton>
        <ElButton size="small" @click="clearSelection">取消选择</ElButton>
      </div>
    </div>

    <!-- 列表 -->
    <div class="link-manager__list">
      <div
        v-for="link in filteredLinks"
        :key="link.id"
        class="link-row"
        :class="{
          'link-row--selected': selectedIds.includes(link.id),
          'link-row--running': isRunning(link.id),
        }"
      >
        <ElCheckbox
          class="link-row__check"
          :model-value="selectedIds.includes(link.id)"
          @change="(val: boolean) => toggleSelect(link.id, val)"
        />

        <div class="link-row__body">
          <div class="link-row__head">
            <span
              class="link-row__dot"
              :class="`link-row__dot--${link.lastStatus || 'idle'}`"
              :title="statusLabel(link.lastStatus)"
            />
            <a
              class="link-row__url"
              :href="link.url"
              target="_blank"
              rel="noopener noreferrer"
              :title="link.url"
              @click.stop
            >
              {{ link.url }}
            </a>
          </div>

          <div class="link-row__meta">
            <span class="link-row__status">{{ statusLabel(link.lastStatus) }}</span>
            <span v-if="link.note" class="link-row__note" :title="link.note">
              {{ link.note }}
            </span>
            <span v-if="link.lastRunAt" class="link-row__time">
              上次采集 {{ formatDateTime(link.lastRunAt) }}
            </span>
            <span v-else-if="link.createdAt" class="link-row__time">
              添加于 {{ formatDateTime(link.createdAt) }}
            </span>
          </div>
        </div>

        <div class="link-row__actions">
          <button
            class="link-row__btn link-row__btn--primary"
            title="开始采集"
            :disabled="isRunning(link.id)"
            @click="handleCollect(link.id)"
          >
            <ElIcon><VideoPlay /></ElIcon>
          </button>
          <button
            class="link-row__btn"
            title="编辑"
            @click="startEdit(link)"
          >
            <ElIcon><Edit /></ElIcon>
          </button>
          <button
            class="link-row__btn"
            title="复制链接"
            @click="handleCopy(link.url)"
          >
            <ElIcon><CopyDocument /></ElIcon>
          </button>
          <button
            class="link-row__btn link-row__btn--danger"
            title="删除"
            @click="handleDelete(link)"
          >
            <ElIcon><Delete /></ElIcon>
          </button>
        </div>
      </div>

      <div v-if="filteredLinks.length === 0" class="link-manager__empty">
        <ElIcon class="link-manager__empty-icon"><LinkIcon /></ElIcon>
        <div class="link-manager__empty-title">
          {{ keyword ? '没有匹配的链接' : '暂无采集链接' }}
        </div>
        <div class="link-manager__empty-hint">
          {{ keyword ? '试试换个关键词' : '点击右上角「添加链接」开始' }}
        </div>
      </div>
    </div>

    <!-- 添加单个链接 -->
    <ElDialog v-model="showAdd" title="添加采集链接" width="480px">
      <ElForm label-position="top">
        <ElFormItem label="链接地址" required>
          <ElInput
            v-model="addForm.url"
            placeholder="https://www.goofish.com/shop?userId=..."
            @keyup.enter="handleAdd"
          />
        </ElFormItem>
        <ElFormItem label="备注">
          <ElInput v-model="addForm.note" placeholder="可选" />
        </ElFormItem>
      </ElForm>
      <template #footer>
        <ElButton @click="showAdd = false">取消</ElButton>
        <ElButton type="primary" :disabled="!addForm.url.trim()" @click="handleAdd">
          添加
        </ElButton>
      </template>
    </ElDialog>

    <!-- 批量添加 -->
    <ElDialog v-model="showBatchAdd" title="批量添加链接" width="520px">
      <p class="dialog-hint">每行一个链接，自动去重、忽略空行</p>
      <ElInput
        v-model="batchAddText"
        type="textarea"
        :rows="10"
        placeholder="https://www.goofish.com/shop?userId=xxx&#10;https://www.goofish.com/shop?userId=yyy"
      />
      <template #footer>
        <ElButton @click="showBatchAdd = false">取消</ElButton>
        <ElButton type="primary" :disabled="!batchAddText.trim()" @click="handleBatchAdd">
          添加
        </ElButton>
      </template>
    </ElDialog>

    <!-- 编辑链接 -->
    <ElDialog v-model="showEdit" title="编辑采集链接" width="480px">
      <ElForm label-position="top">
        <ElFormItem label="链接地址" required>
          <ElInput v-model="editForm.url" />
        </ElFormItem>
        <ElFormItem label="备注">
          <ElInput v-model="editForm.note" placeholder="可选" />
        </ElFormItem>
      </ElForm>
      <template #footer>
        <ElButton @click="showEdit = false">取消</ElButton>
        <ElButton type="primary" :disabled="!editForm.url.trim()" @click="handleEdit">
          保存
        </ElButton>
      </template>
    </ElDialog>
  </div>
</template>

<style lang="scss" scoped>
@use 'sass:color';
$accent: #3b82f6;
$accent-soft: #eff6ff;
$success: #10b981;
$danger: #ef4444;
$warning: #f59e0b;
$border: #e5e7eb;
$bg: #f9fafb;
$text: #1f2937;
$text-light: #6b7280;
$text-muted: #9ca3af;

.link-manager {
  display: flex;
  flex-direction: column;
  gap: 12px;

  &__toolbar {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 12px;
    flex-wrap: wrap;
  }

  &__actions-group {
    display: flex;
    gap: 8px;
    flex-wrap: wrap;
  }

  &__search {
    width: 100%;
  }

  &__batch {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 12px;
    padding: 8px 12px;
    border-radius: 6px;
    background: $bg;
    border: 1px solid transparent;
    transition: all 0.2s;

    &--active {
      background: $accent-soft;
      border-color: color.adjust($accent, $lightness: 25%);
    }
  }

  &__batch-label {
    font-size: 13px;
    color: $text;
  }

  &__batch-actions {
    display: flex;
    gap: 8px;
  }

  &__list {
    display: flex;
    flex-direction: column;
    gap: 6px;
    margin-top: 4px;
  }

  &__empty {
    text-align: center;
    padding: 56px 16px;
    color: $text-muted;
  }

  &__empty-icon {
    font-size: 40px;
    color: $border;
    margin-bottom: 12px;
  }

  &__empty-title {
    font-size: 14px;
    color: $text-light;
    margin-bottom: 4px;
  }

  &__empty-hint {
    font-size: 12px;
    color: $text-muted;
  }
}

.link-row {
  display: flex;
  align-items: flex-start;
  gap: 10px;
  padding: 12px 12px;
  background: #fff;
  border: 1px solid $border;
  border-radius: 8px;
  transition: all 0.15s;

  &:hover {
    border-color: color.adjust($accent, $lightness: 25%);
    box-shadow: 0 2px 6px rgba($accent, 0.06);

    .link-row__actions {
      opacity: 1;
    }
  }

  &--selected {
    background: $accent-soft;
    border-color: color.adjust($accent, $lightness: 15%);
  }

  &--running {
    .link-row__dot--running,
    .link-row__dot--queued {
      animation: pulse 1.4s ease-in-out infinite;
    }
  }

  &__check {
    margin-top: 2px;
    flex-shrink: 0;
  }

  &__body {
    flex: 1;
    min-width: 0;
    display: flex;
    flex-direction: column;
    gap: 6px;
  }

  &__head {
    display: flex;
    align-items: center;
    gap: 8px;
    min-width: 0;
  }

  &__dot {
    width: 8px;
    height: 8px;
    border-radius: 50%;
    flex-shrink: 0;
    background: $text-muted;

    &--idle { background: $text-muted; }
    &--queued { background: $warning; }
    &--running { background: $accent; }
    &--success { background: $success; }
    &--failed { background: $danger; }
  }

  &__url {
    flex: 1;
    min-width: 0;
    font-size: 13px;
    font-weight: 500;
    color: $accent;
    text-decoration: none;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
    transition: color 0.15s;

    &:hover {
      color: color.adjust($accent, $lightness: -10%);
      text-decoration: underline;
    }
  }

  &__meta {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 8px;
    font-size: 12px;
    color: $text-light;
    padding-left: 16px;
  }

  &__status {
    color: $text-light;
  }

  &__note {
    max-width: 200px;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
    padding: 1px 8px;
    border-radius: 10px;
    background: #fef3c7;
    color: #92400e;
  }

  &__time {
    color: $text-muted;
  }

  &__actions {
    display: flex;
    gap: 4px;
    flex-shrink: 0;
    opacity: 0.4;
    transition: opacity 0.15s;
  }

  &__btn {
    width: 28px;
    height: 28px;
    border-radius: 6px;
    border: 1px solid $border;
    background: #fff;
    color: $text-light;
    cursor: pointer;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    padding: 0;
    transition: all 0.15s;

    .el-icon {
      font-size: 14px;
    }

    &:hover:not(:disabled) {
      border-color: $accent;
      color: $accent;
      background: $accent-soft;
    }

    &:disabled {
      opacity: 0.5;
      cursor: not-allowed;
    }

    &--primary {
      border-color: color.adjust($accent, $lightness: 25%);
      color: $accent;
      background: $accent-soft;

      &:hover:not(:disabled) {
        background: $accent;
        color: #fff;
      }
    }

    &--danger:hover:not(:disabled) {
      border-color: $danger;
      color: $danger;
      background: #fef2f2;
    }
  }
}

.dialog-hint {
  margin: 0 0 12px;
  color: $text-light;
  font-size: 12px;
}

@keyframes pulse {
  0%, 100% { opacity: 1; transform: scale(1); }
  50% { opacity: 0.5; transform: scale(1.3); }
}
</style>
