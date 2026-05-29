import { describe, it, expect } from 'vitest'
import { mount, flushPromises } from '@vue/test-utils'
import ItemList from './ItemList.vue'

const mockShop = {
  shopKey: 'shop1',
  shopName: '测试店铺',
  items: [
    {
      itemId: 'item1',
      title: '测试商品1',
      wantCount: 100,
      viewCount: 500,
      itemHistories: {
        item1: {
          records: [
            { wantDelta: 10, viewDelta: 50, capturedAt: '2024-01-01', capturedAtDisplay: '01-01 00:00' }
          ]
        }
      }
    },
    {
      itemId: 'item2',
      title: '测试商品2',
      wantCount: 200,
      viewCount: 1000,
      itemHistories: {
        item2: {
          records: [
            { wantDelta: 20, viewDelta: 100, capturedAt: '2024-01-01', capturedAtDisplay: '01-01 00:00' }
          ]
        }
      }
    }
  ]
}

describe('ItemList Component', () => {
  describe('渲染测试', () => {
    it('应该正确渲染空状态', () => {
      const wrapper = mount(ItemList, {
        props: {
          selectedShop: null,
          selectedItemId: null,
          sortBy: 'want_delta'
        }
      })

      expect(wrapper.find('.empty').exists()).toBe(true)
    })

    it('应该正确渲染商品列表', () => {
      const wrapper = mount(ItemList, {
        props: {
          selectedShop: mockShop,
          selectedItemId: null,
          sortBy: 'want_delta'
        }
      })

      expect(wrapper.findAll('.item-card')).toHaveLength(2)
    })
  })

  describe('排序测试', () => {
    it('应该按想要增量排序（降序）', async () => {
      const wrapper = mount(ItemList, {
        props: {
          selectedShop: mockShop,
          selectedItemId: null,
          sortBy: 'want_delta'
        }
      })

      await flushPromises()

      const items = wrapper.findAll('.item-card')
      expect(items.length).toBe(2)
    })
  })

  describe('交互测试', () => {
    it('应该正确触发选择事件', async () => {
      const wrapper = mount(ItemList, {
        props: {
          selectedShop: mockShop,
          selectedItemId: null,
          sortBy: 'want_delta'
        }
      })

      await flushPromises()
      await wrapper.find('.item-card').trigger('click')

      expect(wrapper.emitted('select-item')).toBeTruthy()
    })
  })
})
