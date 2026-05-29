# 测试配置文件

## Vitest 配置说明

本项目使用 Vitest 作为测试框架。配置文件位于 `vite.config.js` 中。

### 主要配置项

#### test 对象
```javascript
test: {
  globals: true,                    // 全局可用 describe, it, expect 等
  environment: 'jsdom',             // 测试环境
  setupFiles: ['./src/tests/setup.js'], // 测试初始化文件
  include: ['src/**/*.{test,spec}.{js,ts}'], // 测试文件匹配模式
  coverage: { ... }                 // 覆盖率配置
}
```

#### 覆盖率配置
```javascript
coverage: {
  provider: 'v8',                  // 使用 v8 作为覆盖率提供者
  reporter: ['text', 'json', 'html', 'lcov'],  // 报告格式
  reportsDirectory: './coverage',   // 报告输出目录
  include: ['src/**/*.{js,vue}'],  // 需要统计覆盖率的源文件
  exclude: [                        // 排除的文件
    'node_modules',
    'dist',
    '**/*.config.js',
    '**/main.js',
    '**/tests/**'
  ],
  thresholds: {                     // 覆盖率阈值（百分比）
    statements: 80,
    branches: 80,
    functions: 80,
    lines: 80
  }
}
```

## 测试脚本

在 `package.json` 中配置了以下测试脚本：

```json
{
  "scripts": {
    "test": "vitest",
    "test:ui": "vitest --ui",
    "test:coverage": "vitest run --coverage",
    "test:watch": "vitest --watch",
    "test:run": "vitest run"
  }
}
```

## 运行测试

### 1. 开发模式（监听文件变化）
```bash
npm test
# 或
npm run test:watch
```

### 2. 单次运行
```bash
npm run test:run
# 或
npm test -- --run
```

### 3. 生成覆盖率报告
```bash
npm run test:coverage
```

### 4. 可视化测试界面
```bash
npm run test:ui
```

## 测试文件结构

```
src/
├── components/
│   ├── ItemList.test.js          # 组件单元测试
│   ├── ShopList.test.js
│   └── ShopHero.test.js
├── stores/
│   └── analysis.test.js          # Store 单元测试
├── api/
│   └── api.test.js              # API 集成测试
├── utils/
│   └── formatters.test.js       # 工具函数测试
└── tests/
    ├── setup.js                 # 测试环境设置
    ├── integration.test.js      # 集成测试
    └── e2e/
        └── shop-management.test.js  # E2E 测试示例
```

## 覆盖率报告

运行 `npm run test:coverage` 后，会在 `coverage/` 目录生成以下报告：

- `text` - 终端输出
- `json` - JSON 格式（可被 CI 系统使用）
- `html` - HTML 报告（可直接在浏览器打开）
- `lcov` - LCOV 格式（与 IDE 集成）

查看 HTML 报告：
```bash
open coverage/index.html
# 或 Windows
start coverage/index.html
```

## 添加新的测试

### 1. 创建测试文件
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
})
```

### 2. 运行测试
```bash
npm test -- src/components/MyComponent.test.js
```

### 3. 检查覆盖率
```bash
npm run test:coverage
```

## 最佳实践

### ✅ 推荐
1. 测试文件与源文件放在一起，便于管理
2. 测试名称应该清晰描述测试内容
3. 每个测试应该独立，不依赖其他测试
4. 使用 mock 隔离外部依赖

### ❌ 避免
1. 不要测试 UI 细节（如具体的 CSS 类名）
2. 不要测试第三方库的实现
3. 不要创建过于复杂的测试场景
4. 不要忽略异步操作的等待

## CI/CD 集成

在 CI 环境中运行测试：
```bash
npm ci
npm run test:coverage

# 检查覆盖率是否达标
```

GitHub Actions 示例：
```yaml
- name: Run Tests
  run: npm run test:coverage

- name: Upload Coverage
  uses: codecov/codecov-action@v3
  with:
    files: ./coverage/lcov.info
```

## 故障排除

### 测试失败
1. 检查是否正确导入了测试模块
2. 验证 mock 是否正确设置
3. 确保测试环境配置正确

### 覆盖率不达标
1. 查看详细的覆盖率报告
2. 添加缺失的测试用例
3. 排除不需要测试的文件

### 性能问题
1. 使用 `--run` 替代 `--watch`
2. 减少不必要的组件挂载
3. 使用更精确的选择器
