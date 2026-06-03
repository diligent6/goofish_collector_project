import http from './http'

/** 批量启动店铺采集 */
export function batchRunShops(urls: string[]): Promise<{ collected: number; failed: number; task_ids: string[] }> {
  return http.post('/collect/shops/batch-run', { urls })
}

/** 批量启动商品采集 */
export function batchRunItems(urls: string[]): Promise<{ collected: number; failed: number; task_ids: string[] }> {
  return http.post('/collect/items/batch-run', { urls })
}
