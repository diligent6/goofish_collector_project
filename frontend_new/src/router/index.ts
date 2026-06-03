import { createRouter, createWebHistory, type RouteRecordRaw } from 'vue-router'
import AdminLayout from '@/layouts/AdminLayout.vue'

const routes: RouteRecordRaw[] = [
  {
    path: '/',
    component: AdminLayout,
    redirect: '/analytics/shops',
    children: [
      {
        path: 'collect',
        redirect: '/collect/shops',
        meta: { title: '数据采集' },
      },
      {
        path: 'collect/shops',
        name: 'collect-shops',
        component: () => import('@/views/collect/CollectShops.vue'),
        meta: { title: '店铺采集', parent: '数据采集' },
      },
      {
        path: 'collect/items',
        name: 'collect-items',
        component: () => import('@/views/collect/CollectItems.vue'),
        meta: { title: '商品采集', parent: '数据采集' },
      },
      {
        path: 'analytics',
        redirect: '/analytics/shops',
        meta: { title: '数据分析' },
      },
      {
        path: 'analytics/shops',
        name: 'analytics-shops',
        component: () => import('@/views/analytics/AnalyticsShops.vue'),
        meta: { title: '店铺分析', parent: '数据分析' },
      },
      {
        path: 'analytics/items',
        name: 'analytics-items',
        component: () => import('@/views/analytics/AnalyticsItems.vue'),
        meta: { title: '商品分析', parent: '数据分析' },
      },
      {
        path: 'utils/link-converter',
        name: 'link-converter',
        component: () => import('@/views/utils/LinkConverter.vue'),
        meta: { title: '短链接转换', parent: '实用工具' },
      },
      {
        path: 'settings',
        name: 'settings',
        component: () => import('@/views/settings/SettingsIndex.vue'),
        meta: { title: '设置' },
      },
    ],
  },
  {
    path: '/:pathMatch(.*)*',
    name: 'not-found',
    component: () => import('@/views/NotFound.vue'),
  },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
})

router.afterEach((to) => {
  const t = (to.meta.title as string) || '闲鱼采集器'
  document.title = `${t} · 闲鱼采集器`
})

export default router
