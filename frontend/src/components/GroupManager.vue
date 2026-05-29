<template>
  <Teleport to="body">
  <div v-if="visible" class="gm-overlay" @click.self="$emit('close')">
    <div class="gm-modal">
      <div class="gm-head">
        <span class="gm-title">≡ 店铺分组管理</span>
        <button class="gm-close" @click="$emit('close')">×</button>
      </div>
      <div class="gm-body">
        <div class="gm-section-label">分组列表</div>
        <div class="gm-group-list">
          <div v-for="group in groups" :key="group.id" class="gm-group-row">
            <input
              class="gm-group-input"
              :value="group.name"
              :disabled="group.name === '未分组'"
              @change="handleUpdateGroupName(group, $event.target.value)"
              maxlength="20"
            />
            <span class="gm-count">{{ getGroupShopCount(group.id) }}家</span>
            <button v-if="group.name !== '未分组'" class="gm-del" @click="handleDeleteGroup(group)">删除</button>
          </div>
        </div>
        <div class="gm-add-row">
          <input class="gm-add-input" v-model="newGroupName" placeholder="新分组名称" maxlength="20" @keyup.enter="handleAddGroup" />
          <button class="gm-add-btn" @click="handleAddGroup">添加</button>
        </div>
        <div class="gm-section-label" style="margin-top:20px">店铺归属</div>
        <div class="gm-assign-list">
          <div v-for="shop in sortedShops" :key="shop.shopKey" class="gm-assign-row">
            <span class="gm-shop-name">{{ shop.shopName }}</span>
            <select class="gm-select" :value="shop.groupId" @change="$emit('assign-shop', shop.shopKey, $event.target.value)">
              <option v-for="g in groups" :key="g.id" :value="g.id">{{ g.name }}</option>
            </select>
          </div>
        </div>
      </div>
    </div>
  </div>
  </Teleport>
</template>

<script setup>
import { ref, computed } from 'vue'
import { error as notifyError } from '../utils/notification.js'

const props = defineProps({
  visible: { type: Boolean, default: false },
  groups: { type: Array, default: () => [] },
  shops: { type: Array, default: () => [] }
})
const emit = defineEmits(['close', 'add-group', 'update-group', 'delete-group', 'assign-shop'])
const newGroupName = ref('')
const sortedShops = computed(() =>
  [...props.shops].sort((a, b) => (a.shopName || '').localeCompare(b.shopName || '', 'zh-CN'))
)
function getGroupShopCount(groupId) { return props.shops.filter(s => String(s.groupId) === String(groupId)).length }
function handleAddGroup() {
  const name = newGroupName.value.trim()
  if (!name) { notifyError('请输入分组名称'); return }
  if (props.groups.some(g => g.name === name)) { notifyError('已存在同名分组'); return }
  emit('add-group', name)
  newGroupName.value = ''
}
function handleUpdateGroupName(group, value) {
  if (!value.trim()) { notifyError('分组名称不能为空'); return }
  group.name = value.trim()
  emit('update-group')
}
function handleDeleteGroup(group) {
  if (!confirm(`确定删除「${group.name}」？该分组下的店铺将移至未分组。`)) return
  emit('delete-group', group)
}
</script>

<style>
.gm-overlay {
  position: fixed; top: 0; left: 0; right: 0; bottom: 0;
  background: rgba(0,0,0,0.5); backdrop-filter: blur(3px);
  display: flex; align-items: center; justify-content: center;
  z-index: 9999;
}
.gm-modal {
  background: var(--surface); border-radius: 16px;
  width: 560px; max-height: 82vh;
  display: flex; flex-direction: column;
  box-shadow: 0 24px 64px rgba(0,0,0,0.3);
  animation: gm-pop .15s ease;
}
@keyframes gm-pop { from { transform: scale(.96); opacity: 0 } to { transform: scale(1); opacity: 1 } }
.gm-head {
  padding: 18px 22px 14px;
  display: flex; justify-content: space-between; align-items: center;
  border-bottom: 1px solid var(--border); flex-shrink: 0;
}
.gm-title { font-size: 16px; font-weight: 700; color: var(--text-primary); }
.gm-close {
  background: none; border: none; cursor: pointer;
  font-size: 22px; color: var(--text-muted); line-height: 1; padding: 0 4px; border-radius: 4px;
}
.gm-close:hover { color: var(--text-primary); background: var(--surface-hover); }
.gm-body { flex: 1; overflow-y: auto; padding: 18px 22px; }
.gm-section-label { font-size: 13px; font-weight: 600; color: var(--primary); margin-bottom: 10px; }
.gm-group-list { display: flex; flex-direction: column; gap: 8px; margin-bottom: 10px; }
.gm-group-row {
  display: flex; align-items: center; gap: 10px;
  border: 1px solid var(--border); border-radius: 8px; padding: 8px 12px; background: var(--surface);
}
.gm-group-input { flex: 1; border: none; background: transparent; font-size: 14px; color: var(--text-primary); outline: none; }
.gm-group-input:disabled { color: var(--text-muted); cursor: default; }
.gm-count { font-size: 13px; color: var(--text-muted); white-space: nowrap; }
.gm-del {
  font-size: 12px; font-weight: 600; color: var(--danger); background: var(--danger-soft);
  border: 1px solid var(--danger); border-radius: 6px; padding: 3px 10px; cursor: pointer; white-space: nowrap;
}
.gm-del:hover { background: var(--danger); color: white; }
.gm-add-row { display: flex; gap: 8px; }
.gm-add-input {
  flex: 1; border: 1px solid var(--border); border-radius: 8px;
  padding: 8px 12px; font-size: 14px; outline: none;
  background: var(--surface); color: var(--text-primary);
}
.gm-add-input:focus { border-color: var(--primary); }
.gm-add-btn {
  padding: 8px 20px; font-size: 14px; font-weight: 600;
  background: var(--primary); color: white; border: none; border-radius: 8px; cursor: pointer;
}
.gm-add-btn:hover { background: var(--primary-hover); }
.gm-assign-list { display: flex; flex-direction: column; }
.gm-assign-row {
  display: flex; align-items: center; justify-content: space-between;
  padding: 11px 0; border-bottom: 1px solid var(--border-light);
}
.gm-assign-row:last-child { border-bottom: none; }
.gm-shop-name { font-size: 14px; color: var(--text-primary); flex: 1; }
.gm-select {
  border: 1px solid var(--border); border-radius: 6px;
  padding: 5px 10px; font-size: 13px; color: var(--text-primary);
  background: var(--surface); cursor: pointer; outline: none;
}
.gm-select:focus { border-color: var(--primary); }
</style>
