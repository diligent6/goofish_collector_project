import { describe, it, expect } from 'vitest'
import {
  formatNumber,
  formatDelta,
  formatDeltaCell,
  getDeltaClass,
  formatInquiryRate,
  getStatusTagClass,
  getStatusLabel
} from './formatters.js'

describe('formatters', () => {
  describe('formatNumber', () => {
    it('应该正确格式化数字', () => {
      expect(formatNumber(1234)).toBe('1,234')
      expect(formatNumber(1000000)).toBe('1,000,000')
      expect(formatNumber(0)).toBe('0')
    })

    it('应该处理非数字输入', () => {
      expect(formatNumber('abc')).toBe('0')
      expect(formatNumber(null)).toBe('0')
      expect(formatNumber(undefined)).toBe('0')
    })
  })

  describe('formatDelta', () => {
    it('应该正确显示正数', () => {
      expect(formatDelta(100)).toBe('↑ +100')
    })

    it('应该正确显示负数', () => {
      expect(formatDelta(-50)).toBe('↓ 50')
    })

    it('应该正确显示零', () => {
      expect(formatDelta(0)).toBe('0')
    })
  })

  describe('formatDeltaCell', () => {
    it('应该正确显示增量', () => {
      expect(formatDeltaCell(10)).toBe('+10')
      expect(formatDeltaCell(-5)).toBe('-5')
      expect(formatDeltaCell(0)).toBe('0')
    })
  })

  describe('getDeltaClass', () => {
    it('应该返回正确的样式类', () => {
      expect(getDeltaClass(10)).toBe('up')
      expect(getDeltaClass(-5)).toBe('down')
      expect(getDeltaClass(0)).toBe('flat')
    })
  })

  describe('formatInquiryRate', () => {
    it('应该正确计算询单率', () => {
      expect(formatInquiryRate(100, 1000)).toBe('10.00%')
      expect(formatInquiryRate(50, 100)).toBe('50.00%')
    })

    it('应该处理零浏览', () => {
      expect(formatInquiryRate(10, 0)).toBe('-')
    })

    it('应该处理无效输入', () => {
      expect(formatInquiryRate(null, 100)).toBe('0.00%')
      expect(formatInquiryRate(10, null)).toBe('-')
    })
  })

  describe('getStatusTagClass', () => {
    it('应该返回正确的标签类', () => {
      expect(getStatusTagClass('completed')).toBe('tag-success')
      expect(getStatusTagClass('empty')).toBe('tag-warning')
      expect(getStatusTagClass('account_banned')).toBe('tag-danger')
      expect(getStatusTagClass('unknown')).toBe('tag-default')
    })
  })

  describe('getStatusLabel', () => {
    it('应该返回正确的状态文本', () => {
      expect(getStatusLabel('completed')).toBe('已完成')
      expect(getStatusLabel('empty')).toBe('空店铺')
      expect(getStatusLabel('unknown')).toBe('unknown')
    })
  })
})
