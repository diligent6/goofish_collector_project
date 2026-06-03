<script setup lang="ts">
import { ref } from 'vue'

const props = defineProps<{
  itemIds: string[]
}>()

const emit = defineEmits<{
  collect: [ids: string[]]
  clear: []
}>()

function handleCollect() {
  emit('collect', props.itemIds)
}

function handleClear() {
  emit('clear')
}
</script>

<template>
  <div class="collect-basket">
    <ElBadge :value="itemIds.length" :hidden="itemIds.length === 0">
      <ElButton
        type="primary"
        :disabled="itemIds.length === 0"
        @click="handleCollect"
      >
        采集 ({{ itemIds.length }})
      </ElButton>
    </ElBadge>
    <ElButton
      v-if="itemIds.length > 0"
      size="small"
      link
      @click="handleClear"
    >
      清空
    </ElButton>
  </div>
</template>

<style scoped>
.collect-basket {
  display: inline-flex;
  align-items: center;
  gap: 8px;
}
</style>
