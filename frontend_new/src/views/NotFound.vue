<template>
  <div class="page-placeholder">
    <ElResult
      status="404"
      title="404"
      sub-title="页面未找到"
    >
      <template #extra>
        <ElButton type="primary" @click="$router.push('/analytics/shops')">返回首页</ElButton>
      </template>
    </ElResult>
  </div>
</template>

<style scoped>
.page-placeholder {
  display: flex;
  align-items: center;
  justify-content: center;
  height: 100%;
}
</style>
