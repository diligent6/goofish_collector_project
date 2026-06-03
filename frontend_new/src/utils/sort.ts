import type { ItemView, ItemHistory } from '@/api/types'

export type ItemSortField = 'wantDelta' | 'viewDelta' | 'wantCount' | 'viewCount' | 'inquiryRate' | 'capturedAt'

/**
 * 对 items 按字段 + history delta 排序
 */
export function sortItems(
  items: ItemView[],
  field: ItemSortField,
  histories: Record<string, ItemHistory>,
): ItemView[] {
  return [...items].sort((a, b) => {
    switch (field) {
      case 'wantDelta': {
        const da = histories[a.itemId]?.records?.at(-1)?.wantDelta ?? 0
        const db = histories[b.itemId]?.records?.at(-1)?.wantDelta ?? 0
        return db - da
      }
      case 'viewDelta': {
        const da = histories[a.itemId]?.records?.at(-1)?.viewDelta ?? 0
        const db = histories[b.itemId]?.records?.at(-1)?.viewDelta ?? 0
        return db - da
      }
      case 'wantCount':
        return (b.wantCount || 0) - (a.wantCount || 0)
      case 'viewCount':
        return (b.viewCount || 0) - (a.viewCount || 0)
      case 'inquiryRate': {
        const ra = a.viewCount > 0 ? (a.wantCount || 0) / a.viewCount : 0
        const rb = b.viewCount > 0 ? (b.wantCount || 0) / b.viewCount : 0
        return rb - ra
      }
      case 'capturedAt': {
        const da = histories[a.itemId]?.records?.at(-1)?.capturedAt ?? ''
        const db = histories[b.itemId]?.records?.at(-1)?.capturedAt ?? ''
        return db.localeCompare(da)
      }
      default:
        return 0
    }
  })
}
