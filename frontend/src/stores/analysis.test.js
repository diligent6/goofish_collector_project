import { describe, it, expect, beforeEach, vi } from 'vitest'
import { setActivePinia, createPinia } from 'pinia'
import { useAnalysisStore } from './analysis.js'

global.fetch = vi.fn()

describe('Analysis Store', () => {
  let store

  beforeEach(() => {
    setActivePinia(createPinia())
    store = useAnalysisStore()
    vi.clearAllMocks()
  })

  describe('初始状态', () => {
    it('应该有正确的初始值', () => {
      expect(store.analysisData).toBeNull()
      expect(store.selectedShopKey).toBeNull()
      expect(store.selectedItemId).toBeNull()
      expect(store.itemListSort).toBe('want_delta')
      expect(store.shopGroupFilter).toBe('all')
      expect(store.searchKeyword).toBe('')
    })
  })

  describe('loadAnalysis', () => {
    it('应该正确加载分析数据', async () => {
      const mockData = {
        shopCount: 2,
        shops: [
          {
            shopKey: 'shop1',
            shopName: '测试店铺1',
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
      expect(store.selectedShopKey).toBe('shop1')
    })

    it('应该处理加载失败', async () => {
      fetch.mockResolvedValueOnce({
        ok: false,
        status: 500
      })

      await expect(store.loadAnalysis()).rejects.toThrow('加载失败')
    })

    it('应该正确处理空店铺数据', async () => {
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

      expect(store.selectedShopKey).toBeNull()
      expect(store.selectedItemId).toBeNull()
    })
  })

  describe('选择店铺', () => {
    it('应该正确选择店铺', async () => {
      const mockData = {
        shopCount: 2,
        shops: [
          {
            shopKey: 'shop1',
            shopName: '店铺A',
            items: [
              { itemId: 'item1', wantCount: 100 },
              { itemId: 'item2', wantCount: 200 }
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

      expect(store.selectedShopKey).toBe('shop1')
      expect(store.selectedItemId).toBe('item2')
    })

    it('应该处理不存在的店铺', () => {
      store.selectShop('nonexistent')
      expect(store.selectedShop).toBeNull()
    })
  })

  describe('选择商品', () => {
    it('应该正确选择商品', async () => {
      const mockData = {
        shopCount: 1,
        shops: [
          {
            shopKey: 'shop1',
            shopName: '测试店铺',
            items: [
              { itemId: 'item1', wantCount: 100 },
              { itemId: 'item2', wantCount: 200 }
            ]
          }
        ],
        shopGroups: { groups: [], assignments: {} }
      }

      fetch.mockResolvedValueOnce({
        ok: true,
        json: () => Promise.resolve(mockData)
      })

      await store.loadAnalysis()
      store.selectItem('item1')

      expect(store.selectedItemId).toBe('item1')
    })
  })

  describe('getFirstItemId 排序逻辑', () => {
    it('应该按 want_delta 排序', async () => {
      const mockData = {
        shopCount: 1,
        shops: [
          {
            shopKey: 'shop1',
            shopName: '测试店铺',
            items: [
              { itemId: 'item1', wantCount: 100 },
              { itemId: 'item2', wantCount: 200 }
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
      expect(store.selectedItemId).toBe('item2')
    })

    it('应该按 want_count 排序', async () => {
      const mockData = {
        shopCount: 1,
        shops: [
          {
            shopKey: 'shop1',
            shopName: '测试店铺',
            items: [
              { itemId: 'item1', wantCount: 100 },
              { itemId: 'item2', wantCount: 200 }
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
      store.itemListSort = 'want_count'
      store.selectShop('shop1')
      expect(store.selectedItemId).toBe('item2')
    })

    it('应该按 inquiry_rate 排序', async () => {
      const mockData = {
        shopCount: 1,
        shops: [
          {
            shopKey: 'shop1',
            shopName: '测试店铺',
            items: [
              { itemId: 'item1', wantCount: 100, viewCount: 1000 },
              { itemId: 'item2', wantCount: 200, viewCount: 1000 }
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
      store.itemListSort = 'inquiry_rate'
      store.selectShop('shop1')
      expect(store.selectedItemId).toBe('item2')
    })
  })

  describe('计算属性', () => {
    it('shopCount 应该返回正确的店铺数量', async () => {
      const mockData = {
        shopCount: 3,
        shops: [
          { shopKey: 'shop1' },
          { shopKey: 'shop2' },
          { shopKey: 'shop3' }
        ],
        shopGroups: { groups: [], assignments: {} }
      }

      fetch.mockResolvedValueOnce({
        ok: true,
        json: () => Promise.resolve(mockData)
      })

      await store.loadAnalysis()
      expect(store.shopCount).toBe(3)
    })

    it('totalWantCount 应该正确计算总数', async () => {
      const mockData = {
        shopCount: 1,
        shops: [
          {
            shopKey: 'shop1',
            wantCount: 100
          },
          {
            shopKey: 'shop2',
            wantCount: 200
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
    })

    it('totalViewCount 应该正确计算总数', async () => {
      const mockData = {
        shopCount: 1,
        shops: [
          {
            shopKey: 'shop1',
            viewCount: 500
          },
          {
            shopKey: 'shop2',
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
      expect(store.totalViewCount).toBe(1500)
    })

    it('overallInquiryRate 应该正确计算平均询单率', async () => {
      const mockData = {
        shopCount: 1,
        shops: [
          {
            shopKey: 'shop1',
            wantCount: 150,
            viewCount: 1500
          }
        ],
        shopGroups: { groups: [], assignments: {} }
      }

      fetch.mockResolvedValueOnce({
        ok: true,
        json: () => Promise.resolve(mockData)
      })

      await store.loadAnalysis()
      expect(store.overallInquiryRate).toBe('10.00%')
    })

    it('应该处理零浏览数', async () => {
      const mockData = {
        shopCount: 1,
        shops: [
          {
            shopKey: 'shop1',
            wantCount: 0,
            viewCount: 0
          }
        ],
        shopGroups: { groups: [], assignments: {} }
      }

      fetch.mockResolvedValueOnce({
        ok: true,
        json: () => Promise.resolve(mockData)
      })

      await store.loadAnalysis()
      expect(store.overallInquiryRate).toBe('0.00%')
    })
  })

  describe('selectedShop 计算属性', () => {
    it('应该返回正确的店铺', async () => {
      const mockData = {
        shopCount: 2,
        shops: [
          { shopKey: 'shop1', shopName: '店铺A' },
          { shopKey: 'shop2', shopName: '店铺B' }
        ],
        shopGroups: { groups: [], assignments: {} }
      }

      fetch.mockResolvedValueOnce({
        ok: true,
        json: () => Promise.resolve(mockData)
      })

      await store.loadAnalysis()
      store.selectShop('shop2')

      expect(store.selectedShop?.shopKey).toBe('shop2')
      expect(store.selectedShop?.shopName).toBe('店铺B')
    })
  })

  describe('selectedItem 计算属性', () => {
    it('应该返回选中的商品', async () => {
      const mockData = {
        shopCount: 1,
        shops: [
          {
            shopKey: 'shop1',
            items: [
              { itemId: 'item1', wantCount: 100 },
              { itemId: 'item2', wantCount: 200 }
            ]
          }
        ],
        shopGroups: { groups: [], assignments: {} }
      }

      fetch.mockResolvedValueOnce({
        ok: true,
        json: () => Promise.resolve(mockData)
      })

      await store.loadAnalysis()
      store.selectItem('item1')

      expect(store.selectedItem?.itemId).toBe('item1')
    })
  })

  describe('importData', () => {
    it('应该正确导入数据', async () => {
      const mockData = {
        shopCount: 1,
        shops: [{ shopKey: 'shop1' }],
        shopGroups: { groups: [], assignments: {} }
      }

      fetch.mockResolvedValueOnce({
        ok: true,
        json: () => Promise.resolve(mockData)
      })

      const mockFile = new File(['test'], 'test.json', { type: 'application/json' })
      await store.importData(mockFile)

      expect(store.analysisData).toEqual(mockData)
      expect(fetch).toHaveBeenCalledWith(
        '/api/analyze',
        expect.objectContaining({ method: 'POST' })
      )
    })

    it('应该处理导入失败', async () => {
      fetch.mockResolvedValueOnce({
        ok: false,
        status: 400
      })

      const mockFile = new File(['test'], 'test.json', { type: 'application/json' })

      await expect(store.importData(mockFile)).rejects.toThrow('导入失败')
    })
  })

  describe('saveShopDisplayName', () => {
    it('应该正确保存店铺名称', async () => {
      const mockData = {
        shopCount: 1,
        shops: [
          {
            shopKey: 'shop1',
            shopName: '旧名称',
            items: []
          }
        ],
        shopGroups: { groups: [], assignments: {} }
      }

      fetch.mockResolvedValueOnce({
        ok: true,
        json: () => Promise.resolve(mockData)
      })

      await store.loadAnalysis()

      fetch.mockResolvedValueOnce({
        ok: true,
        json: () => Promise.resolve({ shopName: '新名称' })
      })

      await store.saveShopDisplayName('shop1', '新名称')

      expect(store.selectedShop?.shopName).toBe('新名称')
      expect(store.selectedShop?.shopNameCustomized).toBe(true)
    })
  })

  describe('分组管理', () => {
    it('handleAddGroup 应该添加新分组', async () => {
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

      store.handleAddGroup('新分组')

      const hasNewGroup = store.shopGroups.some(g => g.name === '新分组')
      expect(hasNewGroup).toBe(true)
    })

    it('handleAddGroup 应该拒绝重复名称', async () => {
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

      expect(() => store.handleAddGroup('未分组')).toThrow('已存在同名分组')
    })
  })

  describe('shops 过滤', () => {
    it('应该按分组过滤', async () => {
      const mockData = {
        shopCount: 2,
        shops: [
          { shopKey: 'shop1', groupId: 'g1', groupName: '分组A' },
          { shopKey: 'shop2', groupId: 'g2', groupName: '分组B' }
        ],
        shopGroups: {
          groups: [
            { id: 'g1', name: '分组A' },
            { id: 'g2', name: '分组B' }
          ],
          assignments: { shop1: 'g1', shop2: 'g2' }
        }
      }

      fetch.mockResolvedValueOnce({
        ok: true,
        json: () => Promise.resolve(mockData)
      })

      await store.loadAnalysis()

      store.shopGroupFilter = 'g1'
      expect(store.shops).toHaveLength(1)
      expect(store.shops[0].shopKey).toBe('shop1')
    })

    it('应该按关键词搜索', async () => {
      const mockData = {
        shopCount: 2,
        shops: [
          { shopKey: 'shop1', shopName: '店铺A' },
          { shopKey: 'shop2', shopName: '店铺B' }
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
      expect(store.shops[0].shopName).toBe('店铺A')
    })
  })
})
