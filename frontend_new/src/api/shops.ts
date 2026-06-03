import http from './http'

/** 删除店铺 (shop_key 在请求体中传递，因 shop_key 是完整 URL) */
export function deleteShop(shopKey: string): Promise<void> {
  return http.delete('/shops', { data: { shop_key: shopKey } })
}

/** 批量删除店铺 */
export function batchDeleteShops(shopKeys: string[]): Promise<{ deleted: number }> {
  return http.delete('/shops/batch', { data: { shop_keys: shopKeys } })
}

/** 删除店铺采集的商品（从 items + item_records 彻底删除） */
export function deleteShopItem(itemId: string): Promise<void> {
  return http.delete(`/shops/item/${itemId}`)
}
