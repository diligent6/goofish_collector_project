import { describe, it, expect } from 'vitest'
import { mount } from '@vue/test-utils'
import ShopList from './ShopList.vue'

const mockShops = [
  {
    shopKey: 'shop1',
    shopName: '店铺A',
    lastScanStatus: 'completed',
    snapshotCount: 5,
    itemCount: 20
  },
  {
    shopKey: 'shop2',
    shopName: '店铺B',
    lastScanStatus: 'empty',
    snapshotCount: 2,
    itemCount: 0
  }
]

describe('ShopList Component', () => {
  describe('渲染测试', () => {
    it('应该正确渲染空状态', () => {
      const wrapper = mount(ShopList, {
        props: {
          shops: [],
          selectedShopKey: null
        }
      })

      expect(wrapper.find('.empty').exists()).toBe(true)
    })

    it('应该正确渲染店铺列表', () => {
      const wrapper = mount(ShopList, {
        props: {
          shops: mockShops,
          selectedShopKey: null
        }
      })

      expect(wrapper.findAll('.shop-card')).toHaveLength(2)
    })
  })

  describe('店铺选择测试', () => {
    it('应该正确触发选择事件', async () => {
      const wrapper = mount(ShopList, {
        props: {
          shops: mockShops,
          selectedShopKey: null
        }
      })

      await wrapper.find('.shop-card').trigger('click')

      expect(wrapper.emitted('select-shop')).toBeTruthy()
    })
  })
})
