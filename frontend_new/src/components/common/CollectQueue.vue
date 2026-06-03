<script setup lang="ts">
import { ref, computed } from 'vue'
import { ElMessage, ElNotification } from 'element-plus'
import { ShoppingCart } from '@element-plus/icons-vue'
import type { ItemAnalyticsRow } from '@/api/types'
import { runBatchItemCollect, getCollectTask } from '@/api/collect'

const props = defineProps<{
  items: ItemAnalyticsRow[]
}>()

const emit = defineEmits<{
  remove: [itemId: string]
  clear: []
  'collect-complete': [itemIds: string[]]
}>()

const collecting = ref(false)
const panelVisible = ref(false)
const collectionResult = ref<string>('')

const count = computed(() => props.items.length)

function togglePanel() {
  panelVisible.value = !panelVisible.value
}

function expand() {
  panelVisible.value = true
}

type TaskResult = 'success' | 'failed' | 'timeout'

function waitForTask(taskId: string): Promise<TaskResult> {
  return new Promise((resolve) => {
    const poll = setInterval(async () => {
      try {
        const task: any = await getCollectTask(taskId)
        if (task.status === 'success') {
          clearInterval(poll)
          resolve('success')
        }
        if (task.status === 'failed') {
          clearInterval(poll)
          resolve('failed')
        }
      } catch {
        clearInterval(poll)
        resolve('timeout')
      }
    }, 2000)
    setTimeout(() => {
      clearInterval(poll)
      resolve('timeout')
    }, 120000)
  })
}

async function startCollect() {
  if (collecting.value || props.items.length === 0) return
  collecting.value = true
  collectionResult.value = ''

  // 显示采集中的通知
  const collectingNotify = ElNotification({
    title: '采集中',
    message: `正在采集 ${props.items.length} 件商品...`,
    type: 'info',
    duration: 0,
    showClose: false,
  })

  // 立刻清空队列 + 收起抽屉
  const collectedIds = props.items.map((item) => item.itemId)
  emit('clear')
  panelVisible.value = false

  try {
    const urls = props.items
      .map((item) => item.itemUrl || `https://www.goofish.com/item?id=${item.itemId}`)
      .filter(Boolean)

    const res: any = await runBatchItemCollect(urls)
    const taskIds: string[] = res.task_ids || res.taskIds || []

    let allSuccess = true
    if (taskIds.length > 0) {
      const results = await Promise.allSettled(
        taskIds.map((tid: string) => waitForTask(tid))
      )
      for (const result of results) {
        if (result.status === 'fulfilled' && result.value !== 'success') {
          allSuccess = false
        }
        if (result.status === 'rejected') {
          allSuccess = false
        }
      }
    } else {
      allSuccess = false
    }

    if (allSuccess) {
      collectingNotify.close()
      collectionResult.value = `已完成 ${collectedIds.length} 件商品采集`
      emit('collect-complete', collectedIds)
      ElMessage.success(`已完成 ${collectedIds.length} 件商品采集`)
    } else {
      collectingNotify.close()
      collectionResult.value = '采集未全部完成，请检查后重试'
      ElMessage.warning('采集未全部完成，部分商品可能已被跳过或失败')
    }
  } catch (e: any) {
    collectingNotify.close()
    collectionResult.value = `采集失败: ${e.message || '未知错误'}`
    ElMessage.error(`采集失败: ${e.message || '未知错误'}`)
  } finally {
    collecting.value = false
  }
}

defineExpose({ expand })
</script>

<template>
  <!-- 悬浮按钮 -->
  <div v-if="count > 0" class="collect-queue-float" @click="togglePanel">
    <el-badge :value="count" :max="99">
      <el-button type="primary" circle :icon="ShoppingCart" size="large" />
    </el-badge>
  </div>

  <!-- 弹出面板 -->
  <el-drawer
    v-model="panelVisible"
    title="采集队列"
    size="380px"
    :with-header="true"
  >
    <div class="collect-queue">
      <div v-if="collectionResult" class="result-msg">{{ collectionResult }}</div>

      <div class="queue-list">
        <div v-for="item in items" :key="item.itemId" class="queue-item">
          <span class="queue-item__title">{{ item.title || item.itemUrl }}</span>
          <el-button size="small" link type="danger" @click="emit('remove', item.itemId)">移除</el-button>
        </div>
        <div v-if="items.length === 0" class="queue-empty">队列为空</div>
      </div>

      <div class="queue-footer">
        <el-button type="primary" :loading="collecting" @click="startCollect" style="width: 100%">
          {{ collecting ? '采集中...' : `开始采集 (${count})` }}
        </el-button>
        <el-button @click="emit('clear')" style="width: 100%" :disabled="collecting">清空队列</el-button>
      </div>
    </div>
  </el-drawer>
</template>

<style scoped>
.collect-queue-float {
  position: fixed;
  bottom: 30px;
  right: 30px;
  z-index: 2000;
  cursor: pointer;
}

.collect-queue {
  display: flex;
  flex-direction: column;
  height: 100%;
}

.result-msg {
  padding: 8px 12px;
  background: #f0f9eb;
  border-radius: 4px;
  margin-bottom: 12px;
  font-size: 13px;
  color: #67c23a;
}

.queue-list {
  flex: 1;
  overflow-y: auto;
  margin-bottom: 12px;
}

.queue-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 8px 0;
  border-bottom: 1px solid #f0f0f0;
  font-size: 13px;
}

.queue-item__title {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  flex: 1;
  min-width: 0;
  margin-right: 8px;
}

.queue-empty {
  text-align: center;
  color: #999;
  padding: 40px 0;
}

.queue-footer {
  display: flex;
  flex-direction: column;
  gap: 8px;
  padding-top: 12px;
  border-top: 1px solid #eee;
}

/* 自定义图标用纯 CSS 代替 */
.CollectIcon {
  /* 使用 Element Plus 的 ShoppingCart 或 Collection 图标 */
}
</style>
