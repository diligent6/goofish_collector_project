import http from './http'
import type { GroupConfig } from './types'

/** 获取商品分组 */
export function fetchItemGroups(): Promise<GroupConfig> {
  return http.get('/item-groups')
}

/** 保存商品分组 */
export function saveItemGroups(config: GroupConfig): Promise<GroupConfig> {
  return http.put('/item-groups', config)
}
