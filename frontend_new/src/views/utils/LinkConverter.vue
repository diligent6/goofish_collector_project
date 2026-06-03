<template>
  <div class="link-converter">
    <PageHeader title="短链接转换" description="淘宝短链接 → 闲鱼标准商品链接，支持批量转换">
      <template #actions>
        <el-button :icon="CopyDocument" v-if="results.length > 0" @click="copyAll">
          复制全部 ({{ successCount }})
        </el-button>
        <el-button :icon="Delete" v-if="results.length > 0" @click="clear">
          清空
        </el-button>
      </template>
    </PageHeader>

    <el-card shadow="never">
      <el-input
        v-model="input"
        type="textarea"
        :rows="6"
        placeholder="粘贴闲鱼分享链接或文字&#10;&#10;支持格式：&#10;• https://m.tb.cn/xxx 淘宝短链接&#10;• https://www.goofish.com/item?id=xxx&#10;• 【闲鱼】https://m.tb.cn/xxx… 完整分享文本"
      />

      <div class="actions">
        <el-button type="primary" :loading="loading" @click="convert" :icon="Search">
          转换
        </el-button>
        <el-button @click="clear" :disabled="results.length === 0 && !input">
          清空
        </el-button>
        <el-tag v-if="results.length > 0" type="info" effect="plain">
          成功 {{ successCount }} / {{ results.length }}
        </el-tag>
      </div>

      <div v-if="loading" class="loading-hint">
        <el-icon class="is-loading"><Loading /></el-icon>
        正在解析短链接，请稍候...
      </div>

      <div v-if="results.length > 0 && !loading" class="results">
        <div
          v-for="(r, i) in results"
          :key="i"
          :class="['result-row', r.success ? 'success' : 'error']"
        >
          <span class="index">{{ i + 1 }}</span>
          <div class="content">
            <div v-if="r.success" class="url">{{ r.cleanedUrl }}</div>
            <div v-else class="error-msg">{{ r.error }}</div>
          </div>
          <div class="actions-col">
            <el-button
              v-if="r.success"
              link
              type="primary"
              size="small"
              :icon="CopyDocument"
              @click="copy(r.cleanedUrl!)"
            >
              复制
            </el-button>
            <el-button
              v-if="r.success && r.cleanedUrl"
              link
              size="small"
              :icon="View"
              @click="openUrl(r.cleanedUrl!)"
            >
              打开
            </el-button>
          </div>
        </div>
      </div>
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { ref, computed } from 'vue'
import { ElMessage } from 'element-plus'
import { CopyDocument, Delete, Search, View, Loading } from '@element-plus/icons-vue'
import { batchCleanGoofishLinks } from '@/utils/link'
import type { CleanResult } from '@/utils/link'

const input = ref('')
const results = ref<CleanResult[]>([])
const loading = ref(false)

const successCount = computed(() => results.value.filter((r) => r.success).length)

async function convert() {
  const urls = extractUrls(input.value)
  if (urls.length === 0) {
    ElMessage.warning('未找到有效链接，请粘贴闲鱼分享链接')
    return
  }

  loading.value = true
  results.value = []
  try {
    results.value = await batchCleanGoofishLinks(urls)
    const successItems = results.value.filter((r) => r.success)
    if (successItems.length > 0) {
      // 自动复制成功的结果到剪贴板
      const text = successItems.map((r) => r.cleanedUrl).join('\n')
      await navigator.clipboard.writeText(text)
      ElMessage.success(`✅ 转换成功 ${successItems.length} 个，已自动复制到剪贴板`)
    }
    if (results.value.some((r) => !r.success)) {
      ElMessage.warning(`⚠️ ${results.value.filter((r) => !r.success).length} 个转换失败，请检查链接`)
    }
  } catch (e: any) {
    ElMessage.error(`转换失败: ${e.message}`)
  } finally {
    loading.value = false
  }
}

function extractUrls(text: string): string[] {
  // 从文本中提取所有 http/https 链接
  const urlRegex = /https?:\/\/[^\s'"<>）)]+/g
  const matches = text.match(urlRegex)
  if (!matches) return []

  // 去重
  return [...new Set(matches.map((u) => u.replace(/[）)]$/, '')))]
}

function clear() {
  input.value = ''
  results.value = []
}

function copy(text: string) {
  navigator.clipboard.writeText(text).then(() => {
    ElMessage.success('已复制')
  })
}

function copyAll() {
  const text = results.value
    .filter((r) => r.success)
    .map((r) => r.cleanedUrl)
    .join('\n')
  if (!text) return
  navigator.clipboard.writeText(text).then(() => {
    ElMessage.success(`已复制 ${successCount.value} 个链接`)
  })
}

function openUrl(url: string) {
  window.open(url, '_blank')
}
</script>

<style scoped>
.link-converter {
  padding: 20px;
}
.actions {
  margin: 16px 0;
  display: flex;
  gap: 8px;
  align-items: center;
  flex-wrap: wrap;
}
.loading-hint {
  display: flex;
  align-items: center;
  gap: 8px;
  color: #909399;
  font-size: 14px;
  padding: 20px 0;
}
.results {
  margin-top: 8px;
  border: 1px solid #ebeef5;
  border-radius: 4px;
}
.result-row {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 10px 12px;
  border-bottom: 1px solid #f0f0f0;
  font-size: 13px;
}
.result-row:last-child {
  border-bottom: none;
}
.index {
  width: 24px;
  color: #999;
  flex-shrink: 0;
  font-weight: 600;
}
.content {
  flex: 1;
  min-width: 0;
}
.url {
  word-break: break-all;
  color: var(--el-color-primary);
  font-family: monospace;
  font-size: 12px;
}
.error-msg {
  color: var(--el-color-danger);
}
.actions-col {
  flex-shrink: 0;
  display: flex;
  gap: 4px;
}
.success {
  background: #f0f9eb;
}
.error {
  background: #fef0f0;
}
</style>
