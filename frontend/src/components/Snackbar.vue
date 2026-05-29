<template>
  <v-snackbar
    v-model="visible"
    :color="color"
    :timeout="timeout"
    bottom
    right
  >
    <v-icon left>{{ icon }}</v-icon>
    {{ message }}
    <template #action>
      <v-btn text @click="visible = false">
        关闭
      </v-btn>
    </template>
  </v-snackbar>
</template>

<script setup>
import { ref, computed } from 'vue'

const visible = ref(false)
const message = ref('')
const type = ref('info')
const timeout = ref(5000)

const color = computed(() => {
  const colors = {
    success: 'success',
    error: 'error',
    warning: 'warning',
    info: 'info'
  }
  return colors[type.value] || 'info'
})

const icon = computed(() => {
  const icons = {
    success: 'mdi-check-circle',
    error: 'mdi-alert-circle',
    warning: 'mdi-alert',
    info: 'mdi-info'
  }
  return icons[type.value] || 'mdi-info'
})

function show(msg, t = 'info', dur = 5000) {
  message.value = msg
  type.value = t
  timeout.value = dur
  visible.value = true
}

function success(msg) {
  show(msg, 'success')
}

function error(msg) {
  show(msg, 'error', 8000)
}

function warning(msg) {
  show(msg, 'warning')
}

function info(msg) {
  show(msg, 'info')
}

defineExpose({
  show,
  success,
  error,
  warning,
  info
})
</script>
