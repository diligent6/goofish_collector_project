import type { CollectStatus, ItemAnalyticsRow, ItemLink, ShopLink } from '@/api/types'

const now = () => new Date().toISOString()

export interface MockState {
  shopLinks: ShopLink[]
  itemLinks: ItemLink[]
  tasks: Map<string, { status: CollectStatus; progress: number; message?: string; targetKind: 'shop' | 'item'; targetId: string }>
  itemAnalytics: ItemAnalyticsRow[]
}

const seedShopLinks = (): ShopLink[] => [
  {
    id: 's_1',
    url: 'https://www.goofish.com/shop?userId=1234567890',
    note: '示例店铺 A',
    shopKey: 'shop_a',
    lastRunAt: now(),
    lastStatus: 'success',
    createdAt: now(),
  },
  {
    id: 's_2',
    url: 'https://www.goofish.com/shop?userId=2234567890',
    note: '示例店铺 B',
    shopKey: 'shop_b',
    lastRunAt: null,
    lastStatus: 'idle',
    createdAt: now(),
  },
]

const seedItemLinks = (): ItemLink[] => [
  {
    id: 'i_1',
    url: 'https://www.goofish.com/item?id=987654321',
    note: '示例商品 1',
    itemId: 'item_1',
    lastRunAt: now(),
    lastStatus: 'success',
    createdAt: now(),
  },
]

const seedItemAnalytics = (): ItemAnalyticsRow[] =>
  Array.from({ length: 18 }).map((_, i) => ({
    itemId: `item_${i + 1}`,
    title: `示例商品 ${i + 1} - 二手电子产品 9 成新`,
    itemUrl: `https://www.goofish.com/item?id=${100000 + i}`,
    shopKey: i % 3 === 0 ? 'shop_a' : i % 3 === 1 ? 'shop_b' : 'shop_c',
    shopName: i % 3 === 0 ? '店铺 A' : i % 3 === 1 ? '店铺 B' : '店铺 C',
    wantCount: 10 + Math.floor(Math.random() * 200),
    viewCount: 100 + Math.floor(Math.random() * 5000),
    wantDelta: Math.floor(Math.random() * 30) - 5,
    viewDelta: Math.floor(Math.random() * 400) - 50,
    inquiryRate: Math.random() * 0.1,
    lastUpdated: now(),
  }))

export const state: MockState = {
  shopLinks: seedShopLinks(),
  itemLinks: seedItemLinks(),
  tasks: new Map(),
  itemAnalytics: seedItemAnalytics(),
}

export const genId = (prefix = '') => prefix + Math.random().toString(36).slice(2, 10)
