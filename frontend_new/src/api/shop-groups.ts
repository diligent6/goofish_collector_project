import http from './http'
import type { GroupConfig } from './types'

/** 重命名店铺 (shop_key 在请求体中传递，因 shop_key 是完整 URL) */
export function renameShop(shopKey: string, name: string): Promise<void> {
  return http.put('/shops/rename', { shop_key: shopKey, name })
}

/** 保存店铺分组配置 */
export function saveShopGroups(config: GroupConfig): Promise<GroupConfig> {
  return http.put('/shop-groups', config)
}
