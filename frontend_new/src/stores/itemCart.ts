import { defineStore } from 'pinia'
import { computed, ref } from 'vue'

export interface CartItem {
  itemId: string
  itemUrl: string | null
  title: string
  shopKey: string
  shopName: string
  wantCount: number
  viewCount: number
  wantDelta: number
  viewDelta: number
}

export function fallbackItemUrl(item: Pick<CartItem, 'itemId' | 'itemUrl'>): string {
  return item.itemUrl || `https://www.goofish.com/item?id=${item.itemId}`
}

export const useItemCartStore = defineStore('itemCart', () => {
  const items = ref<CartItem[]>([])

  const count = computed(() => items.value.length)

  const ids = computed(() => new Set(items.value.map((i) => i.itemId)))

  const urls = computed(() => items.value.map(fallbackItemUrl))

  function add(item: CartItem) {
    if (ids.value.has(item.itemId)) return
    items.value.push({ ...item })
  }

  function remove(itemId: string) {
    items.value = items.value.filter((i) => i.itemId !== itemId)
  }

  function toggle(item: CartItem) {
    if (ids.value.has(item.itemId)) {
      remove(item.itemId)
    } else {
      add(item)
    }
  }

  function clear() {
    items.value = []
  }

  return { items, count, ids, urls, add, remove, toggle, clear }
})
