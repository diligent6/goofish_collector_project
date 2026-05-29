<template>
  <div class="settings">
    <header class="topbar">
      <div class="topbar-brand">
        <button class="btn btn-ghost btn-icon-sm" @click="$router.push('/')">←</button>
        <div class="brand-logo">⚙️</div>
        <span class="brand-name">设置</span>
      </div>
      <div class="topbar-center"></div>
      <div class="topbar-actions">
        <button class="btn" @click="$router.push('/')">返回</button>
      </div>
    </header>

    <main class="settings-main">
      <div class="settings-panel">
        <h2 class="settings-section-title">主题设置</h2>
        <div class="settings-item">
          <label class="settings-label">主题模式</label>
          <div class="settings-selector">
            <button 
              class="btn" 
              :class="{ active: currentTheme === 'light' }"
              @click="setTheme('light')"
            >
              ☀️ 浅色
            </button>
            <button 
              class="btn" 
              :class="{ active: currentTheme === 'dark' }"
              @click="setTheme('dark')"
            >
              🌙 深色
            </button>
          </div>
        </div>

        <h2 class="settings-section-title">数据管理</h2>
        <div class="settings-item">
          <label class="settings-label">数据导出</label>
          <button class="btn" @click="exportData">📥 导出所有数据</button>
        </div>

        <h2 class="settings-section-title">关于</h2>
        <div class="settings-item">
          <label class="settings-label">版本</label>
          <span class="settings-value">v2.0.0</span>
        </div>
      </div>
    </main>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useAnalysisStore } from '../stores/analysis.js'

const analysisStore = useAnalysisStore()
const currentTheme = ref('light')

function setTheme(theme) {
  currentTheme.value = theme
  document.documentElement.setAttribute('data-theme', theme)
  localStorage.setItem('theme', theme)
}

function exportData() {
  analysisStore.exportData()
}

onMounted(() => {
  currentTheme.value = localStorage.getItem('theme') || 'light'
})
</script>

<style scoped>
.settings {
  height: 100%;
  display: flex;
  flex-direction: column;
}

.settings-main {
  flex: 1;
  padding: 24px;
  display: flex;
  justify-content: center;
  background: var(--bg-secondary);
}

.settings-panel {
  width: 100%;
  max-width: 600px;
  background: var(--bg-primary);
  border-radius: var(--radius);
  padding: 24px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.08);
}

.settings-section-title {
  font-size: 14px;
  font-weight: 600;
  color: var(--text-muted);
  margin-bottom: 16px;
  padding-top: 20px;
  border-top: 1px solid var(--border-light);
}

.settings-section-title:first-child {
  padding-top: 0;
  border-top: none;
}

.settings-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 16px 0;
}

.settings-label {
  font-size: 14px;
  color: var(--text);
}

.settings-value {
  font-size: 14px;
  color: var(--text-muted);
}

.settings-selector {
  display: flex;
  gap: 8px;
}

.settings-selector .btn.active {
  background: var(--accent);
  color: white;
}
</style>
