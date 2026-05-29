import { describe, it, expect } from 'vitest'
import { mount } from '@vue/test-utils'
import ShopHero from './ShopHero.vue'

const mockShop = {
  shopKey: 'shop1',
  shopName: '测试店铺',
  shopUrl: 'https://www.goofish.com/personal?userId=123456',
  lastScanStatus: 'completed',
  snapshotCount: 5,
  itemCount: 100,
  wantCount: 500,
  viewCount: 2000,
  wantDelta: 50,
  viewDelta: 200
}

describe('ShopHero Component', () => {
  describe('渲染测试', () => {
    it('应该正确渲染店铺名称', () => {
      const wrapper = mount(ShopHero, {
        props: { shop: mockShop }
      })

      expect(wrapper.find('.hero-name').text()).toBe('测试店铺')
    })

    it('应该正确渲染状态标签', () => {
      const wrapper = mount(ShopHero, {
        props: { shop: mockShop }
      })

      expect(wrapper.find('.chip-success').exists()).toBe(true)
    })
  })
})
