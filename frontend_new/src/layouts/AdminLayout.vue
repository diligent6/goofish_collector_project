<script setup lang="ts">
import { computed, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import {
  Shop,
  Goods,
  Tools,
  Setting,
  Moon,
  Refresh,
  Sunny,
} from '@element-plus/icons-vue'
import { useThemeStore } from '@/stores/theme'
import { useAnalysisStore } from '@/stores/analysis'

const route = useRoute()
const router = useRouter()
const theme = useThemeStore()
const analysisStore = useAnalysisStore()
const collapsed = ref(false)
const refreshing = ref(false)

const activeMenu = computed(() => route.path)

const breadcrumbs = computed(() => {
  const trail: { label: string; to?: string }[] = [{ label: '首页', to: '/' }]
  const parent = route.meta.parent as string | undefined
  if (parent) trail.push({ label: parent })
  const title = route.meta.title as string | undefined
  if (title) trail.push({ label: title })
  return trail
})

async function refresh() {
  refreshing.value = true
  try {
    const path = route.path
    if (path.startsWith('/analytics/shops')) await analysisStore.load(true)
    else if (path.startsWith('/analytics/items'))
      document.dispatchEvent(new CustomEvent('analytics-items:refresh'))
    else router.go(0)
  } finally {
    refreshing.value = false
  }
}
</script>

<template>
  <ElContainer class="layout">
    <ElAside :width="collapsed ? '64px' : '200px'" class="layout__aside">
      <div class="brand">
        <ElIcon :size="24"><Shop /></ElIcon>
        <span v-if="!collapsed" class="brand__text">闲鱼采集器</span>
      </div>
      <ElMenu
        :default-active="activeMenu"
        :collapse="collapsed"
        :collapse-transition="false"
        router
        class="layout__menu"
      >
        <ElMenuItem index="/analytics/shops">
          <ElIcon><Shop /></ElIcon>
          <template #title>
            <span :title="collapsed ? '店铺管理' : undefined">店铺管理</span>
          </template>
        </ElMenuItem>
        <ElMenuItem index="/analytics/items">
          <ElIcon><Goods /></ElIcon>
          <template #title>
            <span :title="collapsed ? '商品分析' : undefined">商品分析</span>
          </template>
        </ElMenuItem>
        <ElMenuItem index="/utils/link-converter">
          <ElIcon><Tools /></ElIcon>
          <template #title>
            <span :title="collapsed ? '实用工具' : undefined">实用工具</span>
          </template>
        </ElMenuItem>
        <ElMenuItem index="/settings">
          <ElIcon><Setting /></ElIcon>
          <template #title>
            <span :title="collapsed ? '设置' : undefined">设置</span>
          </template>
        </ElMenuItem>
      </ElMenu>
    </ElAside>

    <ElContainer>
      <ElHeader class="layout__header">
        <div class="layout__header-left">
          <ElBreadcrumb separator="/">
            <ElBreadcrumbItem v-for="(b, i) in breadcrumbs" :key="i" :to="b.to ? { path: b.to } : undefined">
              {{ b.label }}
            </ElBreadcrumbItem>
          </ElBreadcrumb>
        </div>
        <div class="layout__header-right">
          <ElButton text :loading="refreshing" @click="refresh">
            <ElIcon><Refresh /></ElIcon>
          </ElButton>
          <ElButton text @click="theme.toggle()">
            <ElIcon><Sunny v-if="theme.mode === 'dark'" /><Moon v-else /></ElIcon>
          </ElButton>
        </div>
      </ElHeader>
      <ElMain class="layout__main">
        <RouterView v-slot="{ Component }">
          <transition name="fade" mode="out-in">
            <component :is="Component" />
          </transition>
        </RouterView>
      </ElMain>
    </ElContainer>
  </ElContainer>
</template>

<style lang="scss" scoped>
.layout {
  height: 100vh;

  &__aside {
    background: var(--app-surface);
    border-right: 1px solid var(--app-border);
    transition: width 0.2s ease;
    overflow: hidden;
  }

  &__menu {
    border-right: none;
    padding-top: 16px;
  }

  &__header {
    display: flex;
    align-items: center;
    justify-content: space-between;
    background: var(--app-surface);
    border-bottom: 1px solid var(--app-border);
    padding: 0 20px;
    height: 60px;
  }

  &__header-left,
  &__header-right {
    display: flex;
    align-items: center;
    gap: 12px;
  }

  &__main {
    background: var(--app-bg);
    padding: 20px;
    overflow: auto;
  }
}

.brand {
  display: flex;
  align-items: center;
  gap: 12px;
  height: 60px;
  padding: 0 20px;
  font-weight: 600;
  font-size: 16px;
  color: var(--el-text-color-primary);
  border-bottom: 1px solid var(--app-border);

  &__text {
    white-space: nowrap;
  }
}

.fade-enter-active,
.fade-leave-active {
  transition: opacity 0.15s ease;
}
.fade-enter-from,
.fade-leave-to {
  opacity: 0;
}
</style>