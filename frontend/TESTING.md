# 测试指南

本项目使用 Vitest 作为测试框架，配合 Vue Test Utils 进行组件测试。

## 📋 测试类型

### 1. 单元测试 (Unit Tests)
- **位置**: `src/**/*.test.js`
- **覆盖范围**: 
  - Pinia Stores (`stores/analysis.test.js`)
  - 工具函数 (`utils/formatters.test.js`)
  - Vue 组件 (`components/*.test.js`)

### 2. 集成测试 (Integration Tests)
- **位置**: `src/tests/integration.test.js`
- **覆盖范围**:
  - Store 之间的交互
  - 组件之间的联动
  - API 调用流程

### 3. API 测试
- **位置**: `src/api/api.test.js`
- **覆盖范围**:
  - API 请求/响应
  - 错误处理
  - 数据格式化

## 🚀 运行测试

### 运行所有测试
```bash
npm test
```

### 运行测试并监听变化
```bash
npm test -- --watch
```

### 运行特定测试文件
```bash
npm test -- src/stores/analysis.test.js
```

### 运行特定测试套件
```bash
npm test -- --grep "应该正确"
```

## 📊 生成覆盖率报告

### 文本报告
```bash
npm run test:coverage
```

### HTML 报告
运行后会在 `coverage/` 目录生成 HTML 报告，可以直接在浏览器中打开 `coverage/index.html` 查看。

### 查看覆盖率阈值
当前配置要求：
- 语句覆盖率: 80%
- 分支覆盖率: 80%
- 函数覆盖率: 80%
- 行覆盖率: 80%

## 🛠️ 编写测试

### 基本结构
```javascript
import { describe, it, expect } from 'vitest'
import { mount } from '@vue/test-utils'
import MyComponent from './MyComponent.vue'

describe('MyComponent', () => {
  describe('功能描述', () => {
    it('应该正确执行某个功能', () => {
      const wrapper = mount(MyComponent, {
        props: {
          // 组件属性
        }
      })
      
      // 断言
      expect(wrapper.text()).toContain('期望的文本')
    })
  })
})
```

### 异步测试
```javascript
it('应该正确处理异步数据', async () => {
  const wrapper = mount(MyComponent)
  
  // 触发异步操作
  await wrapper.vm.loadData()
  
  // 使用 nextTick 确保 DOM 更新
  await wrapper.vm.$nextTick()
  
  expect(wrapper.find('.data-item').exists()).toBe(true)
})
```

### Mock API
```javascript
import { vi } from 'vitest'

it('应该正确显示 API 数据', async () => {
  const mockData = { items: [{ id: 1, name: '测试' }] }
  
  global.fetch = vi.fn().mockResolvedValueOnce({
    ok: true,
    json: () => Promise.resolve(mockData)
  })
  
  const wrapper = mount(MyComponent)
  await wrapper.vm.fetchData()
  
  expect(wrapper.text()).toContain('测试')
})
```

### 测试 Pinia Store
```javascript
import { setActivePinia, createPinia } from 'pinia'
import { useMyStore } from '@/stores/myStore'

it('应该正确更新状态', async () => {
  setActivePinia(createPinia())
  const store = useMyStore()
  
  await store.loadData()
  
  expect(store.items.length).toBeGreaterThan(0)
})
```

## 🎯 最佳实践

### ✅ 应该做的
1. **每个测试只测试一个功能点**
2. **使用描述性的测试名称**
3. **在测试前准备干净的测试数据**
4. **使用 `beforeEach` 清理状态**
5. **优先测试业务逻辑而非实现细节**

### ❌ 不应该做的
1. **不要在测试中硬编码时间相关的数据**
2. **不要测试第三方库的内部实现**
3. **不要创建过于复杂的测试**
4. **不要忽略异步操作的等待**

## 📝 测试文件命名规范

- 单元测试: `{文件名}.test.js`
- 集成测试: `tests/{功能}.test.js`
- E2E 测试: `tests/e2e/{场景}.test.js`

## 🔍 调试技巧

### 查看组件输出
```javascript
console.log(wrapper.html())
console.log(wrapper.vm)
```

### 只运行失败的测试
```bash
npm test -- --reporter=verbose --bail
```

### 在测试中添加断点
```javascript
it('debug test', () => {
  debugger
  // ...
})
```

## 📚 资源链接

- [Vitest 文档](https://vitest.dev/)
- [Vue Test Utils 文档](https://test-utils.vuejs.org/)
- [Vue Testing Handbook](https://lmiller1990.github.io/vue-testing-handbook/)
