<script setup lang="ts">
import { ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { CopyDocument, Delete, ShoppingCart } from '@element-plus/icons-vue'
import { fallbackItemUrl, useItemCartStore } from '@/stores/itemCart'
import { copyToClipboard } from '@/utils/clipboard'
import { formatNumber } from '@/utils/format'

const cart = useItemCartStore()
const visible = ref(false)

function openPanel() {
  visible.value = true
}

async function copyOne(itemId: string) {
  const item = cart.items.find((i) => i.itemId === itemId)
  if (!item) return
  const ok = await copyToClipboard(fallbackItemUrl(item))
  if (ok) ElMessage.success('已复制')
  else ElMessage.error('复制失败')
}

async function copyAll() {
  if (cart.urls.length === 0) return
  const ok = await copyToClipboard(cart.urls.join('\n'))
  if (ok) {
    ElMessage.success(`已复制 ${cart.urls.length} 个链接`)
    visible.value = false
  } else {
    ElMessage.error('复制失败')
  }
}

async function handleClear() {
  try {
    await ElMessageBox.confirm('确定清空收集篮里所有商品？', '清空收集篮', {
      type: 'warning',
      confirmButtonText: '清空',
      cancelButtonText: '取消',
    })
    cart.clear()
    visible.value = false
  } catch {
    /* cancel */
  }
}
</script>

<template>
  <div v-if="cart.count > 0" class="item-cart-float" @click="openPanel">
    <ElBadge :value="cart.count" :max="99">
      <ElButton type="primary" circle :icon="ShoppingCart" size="large" />
    </ElBadge>
  </div>

  <ElDrawer v-model="visible" size="380px">
    <template #header>
      <div class="item-cart__header">
        <span class="item-cart__header-title">收集篮</span>
        <span class="item-cart__header-count">共 {{ cart.count }} 件</span>
      </div>
    </template>
    <div class="item-cart">
      <div v-if="cart.items.length === 0" class="item-cart__empty">收集篮为空</div>
      <div v-else class="item-cart__list">
        <div v-for="(item, index) in cart.items" :key="item.itemId" class="item-cart__row">
          <div class="item-cart__index">{{ index + 1 }}</div>
          <div class="item-cart__info">
            <div class="item-cart__title" :title="item.title">{{ item.title }}</div>
            <div class="item-cart__shop" :title="item.shopName">{{ item.shopName }}</div>
            <div class="item-cart__stats">
              <div class="cart-stat cart-stat--want">
                <span class="cart-stat__label">想要</span>
                <span class="cart-stat__value">{{ formatNumber(item.wantCount) }}</span>
                <span v-if="item.wantDelta > 0" class="cart-stat__delta">
                  +{{ item.wantDelta }}
                </span>
              </div>
              <div class="cart-stat cart-stat--view">
                <span class="cart-stat__label">浏览</span>
                <span class="cart-stat__value">{{ formatNumber(item.viewCount) }}</span>
                <span v-if="item.viewDelta > 0" class="cart-stat__delta">
                  +{{ item.viewDelta }}
                </span>
              </div>
            </div>
          </div>
          <div class="item-cart__actions">
            <ElButton
              size="small"
              :icon="CopyDocument"
              circle
              title="复制链接"
              @click="copyOne(item.itemId)"
            />
            <ElButton
              size="small"
              :icon="Delete"
              circle
              type="danger"
              plain
              title="移除"
              @click="cart.remove(item.itemId)"
            />
          </div>
        </div>
      </div>

      <div class="item-cart__footer">
        <ElButton
          type="primary"
          :disabled="cart.count === 0"
          style="width: 100%"
          @click="copyAll"
        >
          复制全部链接 ({{ cart.count }})
        </ElButton>
        <ElButton
          :disabled="cart.count === 0"
          style="width: 100%"
          @click="handleClear"
        >
          清空收集篮
        </ElButton>
      </div>
    </div>
  </ElDrawer>
</template>

<style lang="scss" scoped>
.item-cart-float {
  position: fixed;
  bottom: 30px;
  right: 30px;
  z-index: 9999;
  cursor: pointer;
}

.item-cart {
  display: flex;
  flex-direction: column;
  height: 100%;

  &__header {
    display: flex;
    align-items: baseline;
    gap: 8px;
  }

  &__header-title {
    font-size: 16px;
    font-weight: 600;
    color: var(--el-text-color-primary);
  }

  &__header-count {
    font-size: 12px;
    color: var(--el-text-color-secondary);
    font-weight: normal;
  }

  &__empty {
    text-align: center;
    color: var(--el-text-color-placeholder);
    padding: 60px 0;
    font-size: 13px;
  }

  &__list {
    flex: 1;
    overflow-y: auto;
    margin-bottom: 12px;
  }

  &__row {
    display: flex;
    align-items: center;
    gap: 8px;
    padding: 10px 0;
    border-bottom: 1px solid var(--el-border-color-lighter);
  }

  &__index {
    flex-shrink: 0;
    width: 22px;
    height: 22px;
    border-radius: 50%;
    background: var(--el-fill-color);
    color: var(--el-text-color-secondary);
    font-size: 12px;
    font-weight: 600;
    font-variant-numeric: tabular-nums;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    align-self: flex-start;
    margin-top: 1px;
  }

  &__info {
    flex: 1;
    min-width: 0;
  }

  &__title {
    font-size: 13px;
    color: var(--el-text-color-primary);
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
    line-height: 1.4;
  }

  &__shop {
    font-size: 12px;
    color: var(--el-text-color-secondary);
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
    margin-top: 2px;
  }

  &__stats {
    display: flex;
    gap: 6px;
    margin-top: 6px;
  }

  &__actions {
    display: flex;
    gap: 4px;
    flex-shrink: 0;
  }

  &__footer {
    display: flex;
    flex-direction: column;
    gap: 8px;
    padding-top: 12px;
    border-top: 1px solid var(--el-border-color-lighter);
  }
}

.cart-stat {
  flex: 1;
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 3px 8px;
  border-radius: 4px;
  font-size: 12px;
  line-height: 1.4;
  min-width: 0;

  &__label {
    color: var(--el-text-color-secondary);
    font-size: 11px;
    flex-shrink: 0;
  }

  &__value {
    font-weight: 600;
    color: var(--el-text-color-primary);
  }

  &__delta {
    color: #10b981;
    font-weight: 500;
    font-size: 11px;
    margin-left: auto;
  }

  &--want {
    background: #fef2f2;
    .cart-stat__value { color: #dc2626; }
  }

  &--view {
    background: #eff6ff;
    .cart-stat__value { color: #2563eb; }
  }
}
</style>
