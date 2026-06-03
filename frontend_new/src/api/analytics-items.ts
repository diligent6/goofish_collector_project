import http from './http'
import type { ItemAnalyticsRow, ItemHistory } from './types'

export interface ItemAnalyticsParams {
  sort?: string
  keyword?: string
  limit?: number
  groupId?: string
}

export interface BatchDeleteResult {
  deleted: number
  failed: number
}

/** 获取商品分析列表 — 来自 manual_items 表 */
export function fetchItemAnalytics(params?: ItemAnalyticsParams): Promise<{ items: ItemAnalyticsRow[] }> {
  return http.get('/analytics/items', { params })
}

/** 获取商品历史趋势 */
export function fetchItemHistory(itemId: string): Promise<ItemHistory> {
  return http.get(`/analytics/items/${itemId}/history`)
}

/** 更新商品信息 */
export function updateItem(itemId: string, data: { url?: string; note?: string; group_id?: number | null }): Promise<void> {
  return http.put(`/analytics/items/${itemId}`, data)
}

/** 删除商品 */
export function deleteItem(itemId: string): Promise<void> {
  return http.delete(`/analytics/items/${itemId}`)
}

/** 批量删除商品 */
export function batchDeleteItems(itemIds: string[]): Promise<BatchDeleteResult> {
  return http.post('/analytics/items/batch-delete', { item_ids: itemIds })
}
