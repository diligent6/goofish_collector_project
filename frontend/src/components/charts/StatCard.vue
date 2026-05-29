<template>
  <div class="stat-card" :class="{ clickable: clickable }" @click="handleClick">
    <div class="stat-icon" :style="{ background: iconBg }">
      {{ icon }}
    </div>
    <div class="stat-content">
      <div class="stat-value">{{ formattedValue }}</div>
      <div class="stat-label">{{ label }}</div>
      <div v-if="delta !== undefined" class="stat-delta" :class="deltaClass">
        {{ formatDelta(delta) }}
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({
  value: { type: [Number, String], default: 0 },
  label: { type: String, default: '' },
  icon: { type: String, default: '📊' },
  iconBg: { type: String, default: 'var(--accent)' },
  delta: { type: Number, default: undefined },
  clickable: { type: Boolean, default: false }
})

const emit = defineEmits(['click'])

const formattedValue = computed(() => {
  const num = Number(props.value) || 0
  if (num >= 10000) {
    return (num / 10000).toFixed(1) + 'w'
  }
  return num.toLocaleString()
})

const deltaClass = computed(() => {
  const d = Number(props.delta) || 0
  if (d > 0) return 'up'
  if (d < 0) return 'down'
  return 'flat'
})

function formatDelta(value) {
  const v = Number(value) || 0
  if (v > 0) return `↑ +${v.toLocaleString()}`
  if (v < 0) return `↓ ${v.toLocaleString()}`
  return '+0'
}

function handleClick() {
  if (props.clickable) {
    emit('click')
  }
}
</script>

<style scoped>
.stat-card {
  display: flex;
  align-items: center;
  gap: 16px;
  padding: 20px;
  background: var(--bg-primary);
  border-radius: var(--radius);
  border: 1px solid var(--border-light);
  transition: all 0.2s ease;
}

.stat-card.clickable {
  cursor: pointer;
}

.stat-card.clickable:hover {
  border-color: var(--accent);
  box-shadow: 0 2px 8px rgba(99, 102, 241, 0.1);
}

.stat-icon {
  width: 48px;
  height: 48px;
  display: flex;
  align-items: center;
  justify-content: center;
  border-radius: 12px;
  font-size: 24px;
  flex-shrink: 0;
}

.stat-content {
  flex: 1;
  min-width: 0;
}

.stat-value {
  font-size: 24px;
  font-weight: 700;
  color: var(--text);
  line-height: 1.2;
}

.stat-label {
  font-size: 13px;
  color: var(--text-muted);
  margin-top: 4px;
}

.stat-delta {
  font-size: 12px;
  font-weight: 500;
  margin-top: 4px;
}

.stat-delta.up {
  color: var(--success);
}

.stat-delta.down {
  color: var(--danger);
}

.stat-delta.flat {
  color: var(--text-muted);
}
</style>
