import { describe, it, expect, beforeEach, vi } from 'vitest'
import { setActivePinia, createPinia } from 'pinia'
import { useAnalysisStore } from '../stores/analysis.js'

global.fetch = vi.fn()

describe('集成测试 - 店铺管理流程', () => {
  let store

  beforeEach(() => {
    setActivePinia(createPinia())
    store = useAnalysisStore()
    vi.clearAllMocks()
  })

  describe('完整店铺选择流程', () => {
    it('应该完成从加载到选择的完整流程', async () => {
      const mockData = {
        shopCount: 1,
        shops: [
          {
            shopKey: 'shop1',
            shopName: '测试店铺',
            wantCount: 100,
            viewCount: 500,
            items: [
              { itemId: 'item1', wantCount: 100, viewCount: 500 }
            ],
            itemHistories: {}
          }
        ],
        shopGroups: { groups: [], assignments: {} }
      }

      fetch.mockResolvedValueOnce({
        ok: true,
        json: () => Promise.resolve(mockData)
      })

      await store.loadAnalysis()
      expect(store.analysisData).toEqual(mockData)

      store.selectShop('shop1')
      expect(store.selectedShopKey).toBe('shop1')
      expect(store.selectedShop).toEqual(mockData.shops[0])
    })

    it('应该正确处理店铺不存在的情况', async () => {
      const mockData = {
        shopCount: 1,
        shops: [
          { shopKey: 'shop1', shopName: '店铺A' }
        ],
        shopGroups: { groups: [], assignments: {} }
      }

      fetch.mockResolvedValueOnce({
        ok: true,
        json: () => Promise.resolve(mockData)
      })

      await store.loadAnalysis()
      store.selectShop('nonexistent')

      expect(store.selectedShop).toBeFalsy()
    })
  })

  describe('筛选器联动测试', () => {
    it('排序切换应该重新选择商品', async () => {
      const mockData = {
        shopCount: 1,
        shops: [
          {
            shopKey: 'shop1',
            shopName: '测试店铺',
            items: [
              { itemId: 'item1', wantCount: 100, viewCount: 500 },
              { itemId: 'item2', wantCount: 200, viewCount: 300 }
            ],
            itemHistories: {
              item1: { records: [{ wantDelta: 10 }] },
              item2: { records: [{ wantDelta: 20 }] }
            }
          }
        ],
        shopGroups: { groups: [], assignments: {} }
      }

      fetch.mockResolvedValueOnce({
        ok: true,
        json: () => Promise.resolve(mockData)
      })

      await store.loadAnalysis()
      store.selectShop('shop1')

      expect(store.selectedItemId).toBe('item2')

      store.itemListSort = 'want_count'
      store.selectShop('shop1')
      expect(store.selectedItemId).toBe('item2')
    })
  })

  describe('数据导入和刷新流程', () => {
    it('应该正确导入新店铺', async () => {
      const mockFile = new File(['test'], 'test.json', { type: 'application/json' })
      const mockData = {
        shopCount: 2,
        shops: [
          { shopKey: 'shop1', shopName: '新店铺1' },
          { shopKey: 'shop2', shopName: '新店铺2' }
        ],
        shopGroups: { groups: [], assignments: {} }
      }

      fetch.mockResolvedValueOnce({
        ok: true,
        json: () => Promise.resolve(mockData)
      })

      await store.importData(mockFile)
      expect(store.shopCount).toBe(2)
    })
  })

  describe('统计数据计算', () => {
    it('应该正确计算多店铺汇总', async () => {
      const mockData = {
        shopCount: 2,
        shops: [
          {
            shopKey: 'shop1',
            wantCount: 100,
            viewCount: 500
          },
          {
            shopKey: 'shop2',
            wantCount: 200,
            viewCount: 1000
          }
        ],
        shopGroups: { groups: [], assignments: {} }
      }

      fetch.mockResolvedValueOnce({
        ok: true,
        json: () => Promise.resolve(mockData)
      })

      await store.loadAnalysis()

      expect(store.totalWantCount).toBe(300)
      expect(store.totalViewCount).toBe(1500)
      expect(store.shopCount).toBe(2)
    })

    it('应该正确计算平均询单率', async () => {
      const mockData = {
        shopCount: 1,
        shops: [
          {
            shopKey: 'shop1',
            wantCount: 30,
            viewCount: 200
          }
        ],
        shopGroups: { groups: [], assignments: {} }
      }

      fetch.mockResolvedValueOnce({
        ok: true,
        json: () => Promise.resolve(mockData)
      })

      await store.loadAnalysis()

      expect(store.overallInquiryRate).toBe('15.00%')
    })

    it('应该处理空数据', async () => {
      const mockData = {
        shopCount: 0,
        shops: [],
        shopGroups: { groups: [], assignments: {} }
      }

      fetch.mockResolvedValueOnce({
        ok: true,
        json: () => Promise.resolve(mockData)
      })

      await store.loadAnalysis()

      expect(store.totalWantCount).toBe(0)
      expect(store.totalViewCount).toBe(0)
      expect(store.shopCount).toBe(0)
    })
  })

  describe('分组管理', () => {
    it('应该正确添加新分组', async () => {
      const mockData = {
        shopCount: 1,
        shops: [{ shopKey: 'shop1' }],
        shopGroups: {
          groups: [{ id: 'g_default', name: '未分组' }],
          assignments: {}
        }
      }

      fetch.mockResolvedValueOnce({
        ok: true,
        json: () => Promise.resolve(mockData)
      })

      await store.loadAnalysis()

      fetch.mockResolvedValueOnce({
        ok: true,
        json: () => Promise.resolve(mockData.shopGroups)
      })

      store.handleAddGroup('测试分组')

      const hasNewGroup = store.shopGroups.some(g => g.name === '测试分组')
      expect(hasNewGroup).toBe(true)
    })
  })

  describe('搜索过滤', () => {
    it('应该正确按关键词过滤店铺', async () => {
      const mockData = {
        shopCount: 3,
        shops: [
          { shopKey: 'shop1', shopName: '店铺A' },
          { shopKey: 'shop2', shopName: '店铺B' },
          { shopKey: 'shop3', shopName: '店铺C' }
        ],
        shopGroups: { groups: [], assignments: {} }
      }

      fetch.mockResolvedValueOnce({
        ok: true,
        json: () => Promise.resolve(mockData)
      })

      await store.loadAnalysis()

      store.searchKeyword = '店铺A'
      expect(store.shops).toHaveLength(1)
      expect(store.shops[0].shopKey).toBe('shop1')
    })
  })
})
