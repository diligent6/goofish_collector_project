import http from './http'
import type { ConfigResponse } from './types'

/** 获取全局采集配置 */
export function getShopConfig(): Promise<ConfigResponse> {
  return http.get('/shops/config')
}

/** 保存全局采集配置 */
export function saveShopConfig(config: { defaultScanLimit: number }): Promise<ConfigResponse> {
  return http.put('/shops/config', config)
}

/** 设置单店采集上限 (scanLimit=null 恢复为使用全局默认) */
export function setShopScanLimit(shopKey: string, scanLimit: number | null): Promise<void> {
  return http.put('/shops/scan-limit', { shop_key: shopKey, scan_limit: scanLimit })
}
