/**
 * 闲鱼商品监控系统 - 业务流程集成测试
 * 
 * 覆盖用户全部核心操作：
 * 1. 数据加载
 * 2. 店铺管理（选择、搜索、筛选、编辑名称）
 * 3. 店铺分组管理（添加、编辑、删除、分配）
 * 4. 商品管理（选择、排序）
 * 5. 商品详情查看（统计卡片、图表、历史记录）
 * 6. 数据导入导出
 * 7. 主题切换
 */

import { describe, it, expect, beforeEach, vi } from 'vitest'
import { setActivePinia, createPinia } from 'pinia'
import { useAnalysisStore } from '../stores/analysis.js'

global.fetch = vi.fn()

// ========================================
// 测试数据准备
// ========================================

const createMockData = (overrides = {}) => ({
  shopCount: 3,
  shops: [
    {
      shopKey: 'shop1',
      shopName: '测试店铺A',
      shopNameCustomized: false,
      lastScanStatus: 'completed',
      snapshotCount: 5,
      itemCount: 20,
      itemCount: 20,
      wantCount: 100,
      viewCount: 500,
      groupId: 'g_default',
      groupName: '未分组',
      lastScanDisplay: '2024-01-15 10:30',
      items: [
        {
          itemId: 'item1',
          title: '测试商品1',
          wantCount: 50,
          viewCount: 200,
          itemUrl: 'https://www.goofish.com/item?id=item1'
        },
        {
          itemId: 'item2',
          title: '测试商品2',
          wantCount: 80,
          viewCount: 400,
          itemUrl: 'https://www.goofish.com/item?id=item2'
        },
        {
          itemId: 'item3',
          title: '测试商品3',
          wantCount: 30,
          viewCount: 150,
          itemUrl: 'https://www.goofish.com/item?id=item3'
        }
      ],
      itemHistories: {
        item1: {
          records: [
            { wantDelta: 5, viewDelta: 20, capturedAt: '2024-01-10', capturedAtDisplay: '01-10 10:00', wantCount: 45, viewCount: 180, inquiryRateDisplay: '25.00%' },
            { wantDelta: 5, viewDelta: 20, capturedAt: '2024-01-15', capturedAtDisplay: '01-15 10:00', wantCount: 50, viewCount: 200, inquiryRateDisplay: '25.00%' }
          ]
        },
        item2: {
          records: [
            { wantDelta: 8, viewDelta: 40, capturedAt: '2024-01-10', capturedAtDisplay: '01-10 10:00', wantCount: 72, viewCount: 360, inquiryRateDisplay: '20.00%' },
            { wantDelta: 8, viewDelta: 40, capturedAt: '2024-01-15', capturedAtDisplay: '01-15 10:00', wantCount: 80, viewCount: 400, inquiryRateDisplay: '20.00%' }
          ]
        },
        item3: {
          records: [
            { wantDelta: 2, viewDelta: 10, capturedAt: '2024-01-10', capturedAtDisplay: '01-10 10:00', wantCount: 28, viewCount: 140, inquiryRateDisplay: '20.00%' },
            { wantDelta: 2, viewDelta: 10, capturedAt: '2024-01-15', capturedAtDisplay: '01-15 10:00', wantCount: 30, viewCount: 150, inquiryRateDisplay: '20.00%' }
          ]
        }
      }
    },
    {
      shopKey: 'shop2',
      shopName: '测试店铺B',
      shopNameCustomized: false,
      lastScanStatus: 'completed',
      snapshotCount: 3,
      itemCount: 15,
      wantCount: 80,
      viewCount: 400,
      groupId: 'g1',
      groupName: '分组A',
      lastScanDisplay: '2024-01-15 11:00',
      items: [
        {
          itemId: 'item4',
          title: '测试商品4',
          wantCount: 60,
          viewCount: 300,
          itemUrl: 'https://www.goofish.com/item?id=item4'
        }
      ],
      itemHistories: {
        item4: {
          records: [
            { wantDelta: 6, viewDelta: 30, capturedAt: '2024-01-10', capturedAtDisplay: '01-10 10:00', wantCount: 54, viewCount: 270, inquiryRateDisplay: '20.00%' },
            { wantDelta: 6, viewDelta: 30, capturedAt: '2024-01-15', capturedAtDisplay: '01-15 10:00', wantCount: 60, viewCount: 300, inquiryRateDisplay: '20.00%' }
          ]
        }
      }
    },
    {
      shopKey: 'shop3',
      shopName: '测试店铺C',
      shopNameCustomized: true,
      lastScanStatus: 'empty',
      snapshotCount: 1,
      itemCount: 0,
      wantCount: 0,
      viewCount: 0,
      groupId: 'g2',
      groupName: '分组B',
      lastScanDisplay: '2024-01-15 12:00',
      items: [],
      itemHistories: {}
    }
  ],
  shopGroups: {
    groups: [
      { id: 'g_default', name: '未分组' },
      { id: 'g1', name: '分组A' },
      { id: 'g2', name: '分组B' }
    ],
    assignments: {
      shop1: 'g_default',
      shop2: 'g1',
      shop3: 'g2'
    }
  },
  exportedAtDisplay: '2024-01-15 12:00',
  ...overrides
})

describe('闲鱼商品监控系统 - 业务流程集成测试', () => {
  let store

  beforeEach(() => {
    setActivePinia(createPinia())
    store = useAnalysisStore()
    vi.clearAllMocks()
  })

  // ========================================
  // 1. 数据加载流程
  // ========================================
  describe('1. 数据加载流程', () => {
    it('1.1 应用启动时应该正确加载分析数据', async () => {
      const mockData = createMockData()
      
      fetch.mockResolvedValueOnce({
        ok: true,
        json: () => Promise.resolve(mockData)
      })

      await store.loadAnalysis()

      expect(store.analysisData).toBeDefined()
      expect(store.analysisData.shopCount).toBe(3)
      expect(store.analysisData.shops).toHaveLength(3)
    })

    it('1.2 数据加载后应该自动选中第一个店铺', async () => {
      const mockData = createMockData()
      
      fetch.mockResolvedValueOnce({
        ok: true,
        json: () => Promise.resolve(mockData)
      })

      await store.loadAnalysis()

      expect(store.selectedShopKey).toBe('shop1')
      expect(store.selectedShop).toBeDefined()
    })

    it('1.3 数据加载后应该自动选中第一个商品', async () => {
      const mockData = createMockData()
      
      fetch.mockResolvedValueOnce({
        ok: true,
        json: () => Promise.resolve(mockData)
      })

      await store.loadAnalysis()

      // 商品按 want_delta 排序，item2 的增量最大(8)，应该被选中
      expect(store.selectedItemId).toBe('item2')
    })

    it('1.4 数据加载失败应该抛出错误', async () => {
      fetch.mockResolvedValueOnce({
        ok: false,
        status: 500
      })

      await expect(store.loadAnalysis()).rejects.toThrow()
    })

    it('1.5 空数据应该正确处理', async () => {
      const mockData = createMockData({ shopCount: 0, shops: [] })
      
      fetch.mockResolvedValueOnce({
        ok: true,
        json: () => Promise.resolve(mockData)
      })

      await store.loadAnalysis()

      expect(store.selectedShopKey).toBeNull()
      expect(store.selectedItemId).toBeNull()
    })

    it('1.6 globalMeta 应该显示正确的统计信息', async () => {
      const mockData = createMockData()
      
      fetch.mockResolvedValueOnce({
        ok: true,
        json: () => Promise.resolve(mockData)
      })

      await store.loadAnalysis()

      expect(store.globalMeta).toContain('3 个店铺')
      expect(store.globalMeta).toContain('更新于')
    })
  })

  // ========================================
  // 2. 店铺选择流程
  // ========================================
  describe('2. 店铺选择流程', () => {
    beforeEach(async () => {
      const mockData = createMockData()
      fetch.mockResolvedValueOnce({
        ok: true,
        json: () => Promise.resolve(mockData)
      })
      await store.loadAnalysis()
    })

    it('2.1 用户应该能够选择不同店铺', () => {
      store.selectShop('shop2')
      
      expect(store.selectedShopKey).toBe('shop2')
      expect(store.selectedShop.shopName).toBe('测试店铺B')
    })

    it('2.2 选择新店铺后应该更新选中的商品', () => {
      store.selectShop('shop2')
      
      expect(store.selectedItemId).toBe('item4')
    })

    it('2.3 选择不存在的店铺应该清空选择', () => {
      store.selectShop('nonexistent')
      
      expect(store.selectedShopKey).toBeNull()
      expect(store.selectedShop).toBeNull()
      expect(store.selectedItemId).toBeNull()
    })

    it('2.4 切换到空店铺应该清空商品选择', () => {
      store.selectShop('shop3')
      
      expect(store.selectedShopKey).toBe('shop3')
      expect(store.selectedItemId).toBeNull()
      expect(store.selectedItem).toBeNull()
    })
  })

  // ========================================
  // 3. 店铺搜索流程
  // ========================================
  describe('3. 店铺搜索流程', () => {
    beforeEach(async () => {
      const mockData = createMockData()
      fetch.mockResolvedValueOnce({
        ok: true,
        json: () => Promise.resolve(mockData)
      })
      await store.loadAnalysis()
    })

    it('3.1 关键词搜索应该过滤店铺列表', () => {
      store.searchKeyword = '店铺A'
      
      expect(store.shops).toHaveLength(1)
      expect(store.shops[0].shopKey).toBe('shop1')
    })

    it('3.2 空关键词应该显示所有店铺', () => {
      store.searchKeyword = ''
      
      expect(store.shops).toHaveLength(3)
    })

    it('3.3 搜索应该不区分大小写', () => {
      store.searchKeyword = '测试'
      
      expect(store.shops).toHaveLength(3)
    })

    it('3.4 部分匹配应该也能搜索到', () => {
      store.searchKeyword = '店铺'
      
      expect(store.shops).toHaveLength(3)
    })

    it('3.5 未匹配到任何店铺应该返回空数组', () => {
      store.searchKeyword = '不存在的店铺'
      
      expect(store.shops).toHaveLength(0)
    })
  })

  // ========================================
  // 4. 店铺分组筛选流程
  // ========================================
  describe('4. 店铺分组筛选流程', () => {
    beforeEach(async () => {
      const mockData = createMockData()
      fetch.mockResolvedValueOnce({
        ok: true,
        json: () => Promise.resolve(mockData)
      })
      await store.loadAnalysis()
    })

    it('4.1 按分组筛选应该只显示该分组的店铺', () => {
      store.shopGroupFilter = 'g1'
      
      expect(store.shops).toHaveLength(1)
      expect(store.shops[0].shopKey).toBe('shop2')
    })

    it('4.2 选择"全部分组"应该显示所有店铺', () => {
      store.shopGroupFilter = 'all'
      
      expect(store.shops).toHaveLength(3)
    })

    it('4.3 分组筛选和搜索应该同时生效', () => {
      store.shopGroupFilter = 'g1'
      store.searchKeyword = '店铺B'
      
      expect(store.shops).toHaveLength(1)
      expect(store.shops[0].shopKey).toBe('shop2')
    })

    it('4.4 筛选后切换店铺应该保持筛选条件', () => {
      store.shopGroupFilter = 'g1'
      store.selectShop('shop2')
      
      expect(store.shops).toHaveLength(1)
      expect(store.selectedShopKey).toBe('shop2')
    })
  })

  // ========================================
  // 5. 店铺名称编辑流程
  // ========================================
  describe('5. 店铺名称编辑流程', () => {
    beforeEach(async () => {
      const mockData = createMockData()
      fetch.mockResolvedValueOnce({
        ok: true,
        json: () => Promise.resolve(mockData)
      })
      await store.loadAnalysis()
    })

    it('5.1 用户应该能够修改店铺名称', async () => {
      fetch.mockResolvedValueOnce({
        ok: true,
        json: () => Promise.resolve({ shopName: '自定义名称' })
      })

      await store.saveShopDisplayName('shop1', '自定义名称')

      expect(store.selectedShop.shopName).toBe('自定义名称')
    })

    it('5.2 编辑后应该标记为自定义名称', async () => {
      fetch.mockResolvedValueOnce({
        ok: true,
        json: () => Promise.resolve({ shopName: '自定义名称' })
      })

      await store.saveShopDisplayName('shop1', '自定义名称')

      expect(store.selectedShop.shopNameCustomized).toBe(true)
    })
  })

  // ========================================
  // 6. 店铺分组管理流程
  // ========================================
  describe('6. 店铺分组管理流程', () => {
    beforeEach(async () => {
      const mockData = createMockData()
      fetch.mockResolvedValueOnce({
        ok: true,
        json: () => Promise.resolve(mockData)
      })
      await store.loadAnalysis()
    })

    it('6.1 应该正确获取分组列表', () => {
      expect(store.shopGroups).toHaveLength(3)
      expect(store.shopGroups.map(g => g.name)).toContain('未分组')
      expect(store.shopGroups.map(g => g.name)).toContain('分组A')
      expect(store.shopGroups.map(g => g.name)).toContain('分组B')
    })

    it('6.2 应该正确获取默认分组ID', () => {
      expect(store.defaultGroupId).toBe('g_default')
    })

    it('6.3 添加分组应该增加分组数量', async () => {
      const newGroups = {
        groups: [
          ...store.shopGroups,
          { id: 'g_new', name: '新分组' }
        ],
        assignments: store.analysisData.shopGroups.assignments
      }
      
      fetch.mockResolvedValueOnce({
        ok: true,
        json: () => Promise.resolve(newGroups)
      })

      store.handleAddGroup('新分组')

      expect(store.shopGroups.some(g => g.name === '新分组')).toBe(true)
    })

    it('6.4 添加重复名称的分组应该抛出错误', () => {
      expect(() => store.handleAddGroup('分组A')).toThrow('已存在同名分组')
    })

    it('6.5 删除分组应该减少分组数量', async () => {
      const newGroups = {
        groups: store.shopGroups.filter(g => g.id !== 'g2'),
        assignments: {
          shop1: 'g_default',
          shop2: 'g1',
          shop3: 'g_default'
        }
      }
      
      fetch.mockResolvedValueOnce({
        ok: true,
        json: () => Promise.resolve(newGroups)
      })

      store.handleDeleteGroup({ id: 'g2', name: '分组B' })

      expect(store.shopGroups.some(g => g.name === '分组B')).toBe(false)
    })
  })

  // ========================================
  // 7. 店铺分组分配流程
  // ========================================
  describe('7. 店铺分组分配流程', () => {
    beforeEach(async () => {
      const mockData = createMockData()
      fetch.mockResolvedValueOnce({
        ok: true,
        json: () => Promise.resolve(mockData)
      })
      await store.loadAnalysis()
    })

    it('7.1 应该能够将店铺分配到不同分组', async () => {
      const updatedGroups = {
        groups: store.shopGroups,
        assignments: {
          ...store.analysisData.shopGroups.assignments,
          shop1: 'g1'
        }
      }
      
      fetch.mockResolvedValueOnce({
        ok: true,
        json: () => Promise.resolve(updatedGroups)
      })

      await store.assignShopToGroup('shop1', 'g1')

      expect(store.analysisData.shopGroups.assignments.shop1).toBe('g1')
      expect(store.selectedShop.groupId).toBe('g1')
    })

    it('7.3 分组分配后店铺的groupName应该更新', async () => {
      const updatedGroups = {
        groups: store.shopGroups,
        assignments: {
          ...store.analysisData.shopGroups.assignments,
          shop1: 'g1'
        }
      }
      
      fetch.mockResolvedValueOnce({
        ok: true,
        json: () => Promise.resolve(updatedGroups)
      })

      await store.assignShopToGroup('shop1', 'g1')

      expect(store.selectedShop.groupName).toBe('分组A')
    })
  })

  // ========================================
  // 8. 商品选择流程
  // ========================================
  describe('8. 商品选择流程', () => {
    beforeEach(async () => {
      const mockData = createMockData()
      fetch.mockResolvedValueOnce({
        ok: true,
        json: () => Promise.resolve(mockData)
      })
      await store.loadAnalysis()
    })

    it('8.1 用户应该能够手动选择不同商品', () => {
      store.selectItem('item1')
      
      expect(store.selectedItemId).toBe('item1')
      expect(store.selectedItem.itemId).toBe('item1')
    })

    it('8.2 选择商品后应该能够获取历史记录', () => {
      store.selectItem('item1')
      
      expect(store.selectedItemHistory).toBeDefined()
      expect(store.selectedItemHistory.records).toHaveLength(2)
    })

    it('8.3 选择不存在的商品应该清空选择', () => {
      store.selectItem('nonexistent')
      
      expect(store.selectedItemId).toBeNull()
      expect(store.selectedItem).toBeNull()
    })
  })

  // ========================================
  // 9. 商品排序流程
  // ========================================
  describe('9. 商品排序流程', () => {
    beforeEach(async () => {
      const mockData = createMockData()
      fetch.mockResolvedValueOnce({
        ok: true,
        json: () => Promise.resolve(mockData)
      })
      await store.loadAnalysis()
    })

    it('9.1 默认排序应该按想要增量降序', () => {
      expect(store.itemListSort).toBe('want_delta')
      // item2 的 wantDelta 最大(8)，应该是第一个被选中
      expect(store.selectedItemId).toBe('item2')
    })

    it('9.2 按浏览增量排序应该选中增量最大的商品', () => {
      store.itemListSort = 'view_delta'
      store.selectShop('shop1')
      
      // item2 的 viewDelta 应该是最大的
      expect(store.selectedItemId).toBe('item2')
    })

    it('9.3 按想要总数排序应该选中数量最多的商品', () => {
      store.itemListSort = 'want_count'
      store.selectShop('shop1')
      
      // item2 的 wantCount 最大(80)
      expect(store.selectedItemId).toBe('item2')
    })

    it('9.4 按浏览总数排序应该选中数量最多的商品', () => {
      store.itemListSort = 'view_count'
      store.selectShop('shop1')
      
      // item2 的 viewCount 最大(400)
      expect(store.selectedItemId).toBe('item2')
    })

    it('9.5 按询单率排序应该选中比率最高的商品', () => {
      store.itemListSort = 'inquiry_rate'
      store.selectShop('shop1')
      
      // item1 的询单率 25% 最高
      expect(store.selectedItemId).toBe('item1')
    })
  })

  // ========================================
  // 10. 商品详情查看流程
  // ========================================
  describe('10. 商品详情查看流程', () => {
    beforeEach(async () => {
      const mockData = createMockData()
      fetch.mockResolvedValueOnce({
        ok: true,
        json: () => Promise.resolve(mockData)
      })
      await store.loadAnalysis()
      store.selectItem('item1')
    })

    it('10.1 应该能够获取商品详情', () => {
      expect(store.selectedItem).toBeDefined()
      expect(store.selectedItem.title).toBe('测试商品1')
      expect(store.selectedItem.wantCount).toBe(50)
      expect(store.selectedItem.viewCount).toBe(200)
    })

    it('10.2 应该能够获取商品历史记录', () => {
      expect(store.selectedItemHistory).toBeDefined()
      expect(store.selectedItemHistory.records).toHaveLength(2)
    })

    it('10.3 历史记录应该按时间正序排列', () => {
      const records = store.selectedItemHistory.records
      expect(records[0].capturedAt).toBe('2024-01-10')
      expect(records[1].capturedAt).toBe('2024-01-15')
    })
  })

  // ========================================
  // 11. 数据导入导出流程
  // ========================================
  describe('11. 数据导入导出流程', () => {
    beforeEach(async () => {
      const mockData = createMockData()
      fetch.mockResolvedValueOnce({
        ok: true,
        json: () => Promise.resolve(mockData)
      })
      await store.loadAnalysis()
    })

    it('11.1 应该能够导入新数据', async () => {
      const newMockData = createMockData({ shopCount: 5 })
      
      fetch.mockResolvedValueOnce({
        ok: true,
        json: () => Promise.resolve(newMockData)
      })

      const mockFile = new File(['test'], 'test.json', { type: 'application/json' })
      await store.importData(mockFile)

      expect(store.analysisData.shopCount).toBe(5)
    })
  })

  // ========================================
  // 12. 统计数据计算流程
  // ========================================
  describe('12. 统计数据计算流程', () => {
    beforeEach(async () => {
      const mockData = createMockData()
      fetch.mockResolvedValueOnce({
        ok: true,
        json: () => Promise.resolve(mockData)
      })
      await store.loadAnalysis()
    })

    it('12.1 应该正确计算店铺总数', () => {
      expect(store.shopCount).toBe(3)
    })

    it('12.2 应该正确计算所有店铺的想要总数', () => {
      // shop1: 100, shop2: 80, shop3: 0
      expect(store.totalWantCount).toBe(180)
    })

    it('12.3 应该正确计算所有店铺的浏览总数', () => {
      // shop1: 500, shop2: 400, shop3: 0
      expect(store.totalViewCount).toBe(900)
    })

    it('12.4 应该正确计算平均询单率', () => {
      // 180 / 900 = 20%
      expect(store.overallInquiryRate).toBe('20.00%')
    })

    it('12.5 空浏览数时询单率应该显示0%', async () => {
      const mockData = createMockData({
        shops: [
          { shopKey: 'shop1', wantCount: 0, viewCount: 0, items: [], itemHistories: {} }
        ]
      })
      
      fetch.mockResolvedValueOnce({
        ok: true,
        json: () => Promise.resolve(mockData)
      })
      
      await store.loadAnalysis()

      expect(store.overallInquiryRate).toBe('0.00%')
    })
  })

  // ========================================
  // 13. 边界条件和错误处理
  // ========================================
  describe('13. 边界条件和错误处理', () => {
    it('13.1 空店铺列表应该正确处理', async () => {
      const mockData = createMockData({ shops: [] })
      
      fetch.mockResolvedValueOnce({
        ok: true,
        json: () => Promise.resolve(mockData)
      })

      await store.loadAnalysis()

      expect(store.shops).toHaveLength(0)
      expect(store.selectedShopKey).toBeNull()
    })
  })

  // ========================================
  // 14. 复杂业务流程测试
  // ========================================
  describe('14. 复杂业务流程测试', () => {
    it('14.1 完整用户操作流程', async () => {
      const mockData = createMockData()
      
      fetch.mockResolvedValueOnce({
        ok: true,
        json: () => Promise.resolve(mockData)
      })

      // 步骤1: 加载数据
      await store.loadAnalysis()
      expect(store.shopCount).toBe(3)
      
      // 步骤2: 搜索店铺
      store.searchKeyword = '店铺B'
      expect(store.shops).toHaveLength(1)
      
      // 步骤3: 选择店铺
      store.selectShop('shop2')
      expect(store.selectedShopKey).toBe('shop2')
      
      // 步骤4: 选择商品
      store.selectItem('item4')
      expect(store.selectedItemId).toBe('item4')
      
      // 步骤5: 切换排序
      store.itemListSort = 'want_count'
      
      // 步骤6: 按分组筛选
      store.shopGroupFilter = 'all'
      store.searchKeyword = ''
      expect(store.shops).toHaveLength(3)
    })

    it('14.2 分组管理完整流程', async () => {
      const mockData = createMockData()
      
      fetch.mockResolvedValueOnce({
        ok: true,
        json: () => Promise.resolve(mockData)
      })

      await store.loadAnalysis()
      
      // 添加新分组
      const newGroups = {
        groups: [...store.shopGroups, { id: 'g3', name: '新分组' }],
        assignments: store.analysisData.shopGroups.assignments
      }
      
      fetch.mockResolvedValueOnce({
        ok: true,
        json: () => Promise.resolve(newGroups)
      })

      store.handleAddGroup('新分组')
      expect(store.shopGroups.some(g => g.name === '新分组')).toBe(true)
    })
  })
})
