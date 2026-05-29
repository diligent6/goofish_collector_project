<template>
  <div class="data-overview">
    <div class="stats-grid">
      <StatCard
        v-for="stat in stats"
        :key="stat.key"
        :value="stat.value"
        :label="stat.label"
        :icon="stat.icon"
        :icon-bg="stat.iconBg"
        :delta="stat.delta"
      />
    </div>

    <div class="charts-grid">
      <div class="chart-card">
        <BarChart
          title="店铺商品数量 Top5"
          :data="shopItemChartData"
          x-key="name"
          y-key="value"
          height="280px"
          color="#6366f1"
        />
      </div>
      <div class="chart-card">
        <PieChart
          title="店铺分组分布"
          :data="groupChartData"
          height="280px"
        />
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import StatCard from './StatCard.vue'
import BarChart from './BarChart.vue'
import PieChart from './PieChart.vue'

const props = defineProps({
  analysisData: { type: Object, default: null }
})

const stats = computed(() => {
  if (!props.analysisData) {
    return []
  }

  const shops = props.analysisData.shops || []
  const totalItems = shops.reduce((sum, shop) => sum + (shop.itemCount || 0), 0)
  const totalWant = shops.reduce((sum, shop) => sum + (shop.stats?.totalWant || 0), 0)
  const totalView = shops.reduce((sum, shop) => sum + (shop.stats?.totalView || 0), 0)

  return [
    {
      key: 'shops',
      value: shops.length,
      label: '监控店铺',
      icon: '🏪',
      iconBg: 'linear-gradient(135deg, #6366f1, #8b5cf6)'
    },
    {
      key: 'items',
      value: totalItems,
      label: '商品总数',
      icon: '📦',
      iconBg: 'linear-gradient(135deg, #22c55e, #16a34a)'
    },
    {
      key: 'want',
      value: totalWant,
      label: '总想要数',
      icon: '❤️',
      iconBg: 'linear-gradient(135deg, #ef4444, #dc2626)'
    },
    {
      key: 'view',
      value: totalView,
      label: '总浏览数',
      icon: '👁️',
      iconBg: 'linear-gradient(135deg, #3b82f6, #2563eb)'
    }
  ]
})

const shopItemChartData = computed(() => {
  if (!props.analysisData?.shops) return []
  return [...props.analysisData.shops]
    .sort((a, b) => (b.itemCount || 0) - (a.itemCount || 0))
    .slice(0, 5)
    .map(shop => ({
      name: shop.shopName?.slice(0, 8) || '未知',
      value: shop.itemCount || 0
    }))
})

const groupChartData = computed(() => {
  if (!props.analysisData?.shopGroups?.groups) return []
  const groups = props.analysisData.shopGroups.groups
  const assignments = props.analysisData.shopGroups.assignments || {}

  const counts = {}
  Object.values(assignments).forEach(groupId => {
    counts[groupId] = (counts[groupId] || 0) + 1
  })

  return groups.map(group => ({
    name: group.name,
    value: counts[group.id] || 0
  })).filter(item => item.value > 0)
})
</script>

<style scoped>
.data-overview {
  display: flex;
  flex-direction: column;
  gap: 20px;
}

.stats-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
  gap: 16px;
}

.charts-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(350px, 1fr));
  gap: 20px;
}

.chart-card {
  background: var(--bg-primary);
  border-radius: var(--radius);
  border: 1px solid var(--border-light);
  padding: 20px;
}

@media (max-width: 768px) {
  .charts-grid {
    grid-template-columns: 1fr;
  }

  .stats-grid {
    grid-template-columns: repeat(2, 1fr);
  }
}
</style>
