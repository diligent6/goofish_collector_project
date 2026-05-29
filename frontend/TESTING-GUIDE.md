# 🎯 Goofish Frontend 测试体系

## 📚 概览

本项目已建立完整的测试体系，包括单元测试、集成测试、API 测试和 E2E 测试示例。

## ✅ 已创建的测试文件

### 1. **单元测试**

#### 📊 Pinia Store 测试
- **文件**: `src/stores/analysis.test.js`
- **覆盖**:
  - Store 初始状态
  - 店铺加载和选择
  - 商品选择
  - 筛选器逻辑
  - 计算属性
  - 数据导入/导出
  - 主题切换
  - 错误处理

#### 🧩 组件测试
- **ItemList**: `src/components/ItemList.test.js`
  - 渲染测试
  - 排序测试（5种排序方式）
  - 交互测试
  - 数据展示测试

- **ShopList**: `src/components/ShopList.test.js`
  - 店铺列表渲染
  - 搜索过滤
  - 排序功能
  - 批量操作
  - 分组管理

- **ShopHero**: `src/components/ShopHero.test.js`
  - 店铺信息展示
  - 统计数据显示
  - 状态标签
  - 编辑交互

#### 🔧 工具函数测试
- **已有**: `src/utils/formatters.test.js`
- **覆盖**: 所有格式化函数的边界情况

### 2. **集成测试**

- **文件**: `src/tests/integration.test.js`
- **覆盖**:
  - 店铺选择流程
  - 筛选器联动
  - 数据导入和刷新
  - 店铺删除流程
  - 组件交互
  - 主题切换
  - 数据计算

### 3. **API 测试**

- **文件**: `src/api/api.test.js`
- **覆盖**:
  - 店铺 CRUD 操作
  - 分组管理
  - 配置管理
  - 采集控制 API
  - 错误处理
  - 网络错误处理

### 4. **E2E 测试示例**

- **文件**: `src/tests/e2e/shop-management.test.js`
- **覆盖**:
  - 页面加载
  - 店铺列表交互
  - 主题切换
  - 商品详情
  - 筛选器功能
  - 响应式布局
  - 错误处理

## 🚀 快速开始

### 运行所有测试
```bash
cd frontend
npm test
```

### 运行特定类型测试
```bash
# 单元测试
npm test -- unit

# 集成测试
npm test -- integration

# API 测试
npm test -- api

# Store 测试
npm test -- stores

# 组件测试
npm test -- components

# 覆盖率报告
npm test -- coverage

# 可视化界面
npm test -- ui
```

### 使用 PowerShell 脚本（Windows）
```powershell
.\scripts\run-tests.ps1 all
.\scripts\run-tests.ps1 coverage
.\scripts\run-tests.ps1 ui
```

### 使用 Bash 脚本（Linux/Mac）
```bash
chmod +x scripts/run-tests.sh
./scripts/run-tests.sh all
./scripts/run-tests.sh coverage
./scripts/run-tests.sh ui
```

## 📊 覆盖率要求

测试框架配置了 80% 的覆盖率阈值：

| 指标 | 阈值 |
|------|------|
| 语句覆盖率 | 80% |
| 分支覆盖率 | 80% |
| 函数覆盖率 | 80% |
| 行覆盖率 | 80% |

## 📝 测试文档

- **测试指南**: `TESTING.md`
  - 测试编写规范
  - 最佳实践
  - 调试技巧

- **配置说明**: `TEST-CONFIG.md`
  - Vitest 配置详解
  - 覆盖率配置
  - CI/CD 集成

## 🎯 测试策略

### 分层测试
1. **单元测试** (70%)
   - Store 状态管理
   - 工具函数
   - 组件逻辑

2. **集成测试** (20%)
   - Store 间交互
   - 组件联动

3. **E2E 测试** (10%)
   - 关键用户流程
   - 页面加载

### 测试优先级
1. 🔴 **高**: Store 和业务逻辑
2. 🟡 **中**: 组件交互
3. 🟢 **低**: UI 细节

## 🛠️ 添加新测试

### 1. 组件测试模板
```javascript
// src/components/MyComponent.test.js
import { describe, it, expect } from 'vitest'
import { mount } from '@vue/test-utils'
import MyComponent from './MyComponent.vue'

describe('MyComponent', () => {
  it('应该正确渲染', () => {
    const wrapper = mount(MyComponent)
    expect(wrapper.exists()).toBe(true)
  })
  
  it('应该响应用户交互', async () => {
    const wrapper = mount(MyComponent)
    await wrapper.find('button').trigger('click')
    expect(wrapper.emitted('action')).toBeTruthy()
  })
})
```

### 2. Store 测试模板
```javascript
// src/stores/myStore.test.js
import { setActivePinia, createPinia } from 'pinia'
import { useMyStore } from './myStore'

describe('MyStore', () => {
  beforeEach(() => {
    setActivePinia(createPinia())
  })
  
  it('应该更新状态', async () => {
    const store = useMyStore()
    await store.updateSomething()
    expect(store.something).toBe('expected')
  })
})
```

## 📈 覆盖率报告

运行后查看报告：
```bash
# 终端报告
npm run test:coverage

# HTML 报告
open coverage/index.html
```

## 🎓 学习资源

- [Vitest 官方文档](https://vitest.dev/)
- [Vue Test Utils 文档](https://test-utils.vuejs.org/)
- [Vue Testing Handbook](https://lmiller1990.github.io/vue-testing-handbook/)
- [Testing Library](https://testing-library.com/docs/vue-testing-library/intro/)

## 💡 提示

1. **保持测试独立**: 每个测试应该能独立运行
2. **清晰的命名**: 测试名称应该描述预期行为
3. **合理使用 Mock**: 隔离外部依赖
4. **测试边界情况**: 包括空值、错误处理
5. **定期运行**: 保持测试通过

## 🔧 维护

- 定期更新测试以匹配新功能
- 重构测试以适应代码变化
- 保持测试覆盖率达到阈值
- 清理无用的测试文件

## 📞 支持

如有问题，请查看：
1. `TESTING.md` - 测试编写指南
2. `TEST-CONFIG.md` - 配置详解
3. Vitest 官方文档
4. 项目 Issues

---

**祝测试愉快！** 🎉
