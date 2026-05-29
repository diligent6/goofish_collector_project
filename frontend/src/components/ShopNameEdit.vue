<template>
  <v-dialog 
    :model-value="visible" 
    @update:model-value="$emit('cancel')"
    max-width="400px"
  >
    <v-card>
      <v-card-title class="justify-space-between items-center">
        <span class="font-weight-bold">编辑店铺名称</span>
        <v-btn icon @click="$emit('cancel')">
          <v-icon>mdi-close</v-icon>
        </v-btn>
      </v-card-title>
      
      <v-card-text>
        <v-container>
          <v-text-field
            v-model="localValue"
            placeholder="请输入店铺名称"
            maxlength="40"
            @keyup.enter="handleSave"
            ref="inputRef"
            density="compact"
          />
        </v-container>
      </v-card-text>
      
      <v-card-actions>
        <v-btn text @click="$emit('cancel')">取消</v-btn>
        <v-btn text color="primary" @click="handleSave">保存</v-btn>
      </v-card-actions>
    </v-card>
  </v-dialog>
</template>

<script setup>
import { ref, watch, nextTick } from 'vue'
import { error as notifyError } from '../utils/notification.js'

const props = defineProps({
  visible: { type: Boolean, default: false },
  value: { type: String, default: '' }
})

const emit = defineEmits(['save', 'cancel'])

const localValue = ref(props.value)
const inputRef = ref(null)

watch(() => props.value, (val) => {
  localValue.value = val
})

watch(() => props.visible, (val) => {
  if (val) {
    nextTick(() => {
      const input = inputRef.value?.$el?.querySelector('input')
      input?.focus()
    })
  }
})

function handleSave() {
  const name = localValue.value.trim()
  if (!name) {
    notifyError('店铺名称不能为空')
    return
  }
  emit('save', name)
}
</script>
