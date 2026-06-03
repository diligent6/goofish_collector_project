import http from './http'
import type { ShopLink, ItemLink, CollectTask } from './types'

// ====== 店铺链接 ======

export function listShopLinks(): Promise<{ items: ShopLink[] }> {
  return http.get('/collect/shop-links')
}

export function createShopLink(data: { url: string; note?: string }): Promise<ShopLink> {
  return http.post('/collect/shop-links', data)
}

export function updateShopLink(id: string, data: { url?: string; note?: string }): Promise<ShopLink> {
  return http.put(`/collect/shop-links/${id}`, data)
}

export function deleteShopLink(id: string): Promise<void> {
  return http.delete(`/collect/shop-links/${id}`)
}

export function importShopsExcel(file: File, linkColumn?: string, sheetName?: string): Promise<{ inserted: number; skipped: number }> {
  const form = new FormData()
  form.append('file', file)
  if (linkColumn) form.append('linkColumn', linkColumn)
  if (sheetName) form.append('sheetName', sheetName)
  return http.post('/collect/shop-links/import', form, {
    headers: { 'Content-Type': 'multipart/form-data' },
  })
}

// ====== 商品链接 ======

export function listItemLinks(): Promise<{ items: ItemLink[] }> {
  return http.get('/collect/item-links')
}

export function createItemLink(data: { url: string; note?: string }): Promise<ItemLink> {
  return http.post('/collect/item-links', data)
}

export function updateItemLink(id: string, data: { url?: string; note?: string }): Promise<ItemLink> {
  return http.put(`/collect/item-links/${id}`, data)
}

export function deleteItemLink(id: string): Promise<void> {
  return http.delete(`/collect/item-links/${id}`)
}

export function batchCreateItemLinks(urls: string[], groupId?: number | null): Promise<{ inserted: number; skipped: number }> {
  return http.post('/collect/item-links/batch', { urls, groupId })
}

// ====== 采集执行 ======

export function runShopCollect(linkId: string): Promise<CollectTask> {
  return http.post(`/collect/shops/${linkId}/run`)
}

export function runBatchShopCollect(urls: string[]): Promise<{ collected: number; failed: number; task_ids: string[] }> {
  return http.post('/collect/shops/batch-run', { urls })
}

export function runItemCollect(linkId: string): Promise<CollectTask> {
  return http.post(`/collect/items/${linkId}/run`)
}

export function runBatchItemCollect(urls: string[]): Promise<{ collected: number; failed: number; task_ids: string[] }> {
  return http.post('/collect/items/batch-run', { urls })
}

// ====== 任务状态 ======

export function getCollectTask(taskId: string): Promise<CollectTask> {
  return http.get(`/collect/tasks/${taskId}`)
}

export interface TaskHistoryParams {
  page?: number
  pageSize?: number
}

export interface TaskHistoryResponse {
  items: TaskHistoryItem[]
  total: number
  page: number
  pageSize: number
}

export interface TaskHistoryItem {
  taskId: string
  status: string
  createdAt: string
  shopCount: number
  totalItems: number
  shops: { shopName: string; itemCount: number }[]
}

export function getTaskHistory(params?: TaskHistoryParams): Promise<TaskHistoryResponse> {
  return http.get('/collect/tasks/history', { params })
}

export function deleteTask(taskId: string): Promise<{ ok: boolean }> {
  return http.delete(`/collect/tasks/${taskId}`)
}

export function batchDeleteTasks(taskIds: string[]): Promise<{ ok: boolean; deletedTasks: number }> {
  return http.post('/collect/tasks/batch-delete', { task_ids: taskIds })
}

export function listTasks(): Promise<CollectTask[]> {
  return http.get('/collect/tasks')
}
