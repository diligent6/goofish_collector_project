# 闲鱼采集分析系统 (Goofish Collector & Analytics)

> 闲鱼（Goofish）店铺商品数据采集、历史快照追踪与可视化分析平台。

![Python](https://img.shields.io/badge/Python-3.10+-blue) ![FastAPI](https://img.shields.io/badge/FastAPI-0.115+-green) ![Vue 3](https://img.shields.io/badge/Vue_3-3.5+-brightgreen) ![Playwright](https://img.shields.io/badge/Playwright-1.49+-orange) ![SQLite](https://img.shields.io/badge/SQLite-3-blue)

---

## 目录

- [项目概述](#项目概述)
- [系统架构](#系统架构)
- [项目结构](#项目结构)
- [技术栈](#技术栈)
- [前置要求](#前置要求)
- [快速启动](#快速启动)
  - [1. 后端 API 服务](#1-后端-api-服务)
  - [2. 前端 Web 界面](#2-前端-web-界面)
  - [3. 采集系统](#3-采集系统)
  - [4. 后台 Worker（可选）](#4-后台-worker可选)
- [配置说明](#配置说明)
  - [采集配置 (config.yaml)](#采集配置-configyaml)
  - [后端配置](#后端配置)
  - [前端配置 (vite.config.ts)](#前端配置-viteconfigts)
- [API 文档](#api-文档)
- [前端界面](#前端界面)
- [数据模型](#数据模型)
- [Docker 部署](#docker-部署)
- [代理 IP 配置](#代理-ip-配置)
- [常见问题](#常见问题)
- [开发指南](#开发指南)

---

## 项目概述

本系统用于**自动化采集闲鱼平台店铺及商品数据**，并提供**历史快照追踪**与**可视化分析**功能：

- **数据采集** — 通过 Playwright 浏览器自动化，从 Excel 或数据库读取店铺链接，逐店采集在售商品链接及商品详情（标题、想要数、浏览数）
- **历史追踪** — 每次采集以"快照"形式追加保存，可追溯每条商品的想要/浏览变化趋势
- **数据分析** — Web 端可视化面板，支持按店铺/商品/分组多维度分析，排序筛选
- **采集任务管理** — 后台 Worker 进程轮询任务队列，支持店铺/商品单条或批量采集
- **代理 IP 轮换** — 内置代理池，支持 API 动态提取/静态列表，自动应对反爬风控

---

## 系统架构

```
┌─────────────────────────────────────────────────────────────┐
│                        用户浏览器                            │
│              (Vue 3 SPA · Element Plus UI)                   │
└──────────────────────────┬──────────────────────────────────┘
                           │ HTTP (axios)
                           ▼
┌─────────────────────────────────────────────────────────────┐
│                    FastAPI Backend (:8765)                    │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌───────────────┐  │
│  │ 采集路由  │ │ 分析路由  │ │ 店铺路由  │ │ 设置/工具路由  │  │
│  └────┬─────┘ └────┬─────┘ └────┬─────┘ └───────┬───────┘  │
│       │            │            │               │           │
│  ┌────▼────────────▼────────────▼───────────────▼───────┐  │
│  │              Service / DAO 层 (SQLAlchemy)            │  │
│  └──────────────────────┬───────────────────────────────┘  │
│                          │                                  │
│  ┌──────────────────────▼───────────────────────────────┐  │
│  │              SQLite (database/goofish.db)             │  │
│  └──────────────────────────────────────────────────────┘  │
│                          ▲                                  │
│                          │ 共享数据库                        │
│  ┌──────────────────────┴───────────────────────────────┐  │
│  │              Worker 后台采集进程 (worker.py)           │  │
│  │   轮询 collect_tasks → 调用 Playwright 采集引擎       │  │
│  └──────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────┘
         ▲
         │ Playwright (浏览器自动化)
         ▼
┌─────────────────────────────────────────────────────────────┐
│              Goofish Collector 采集引擎                       │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌───────────────┐  │
│  │ 店铺采集  │ │ 商品采集  │ │ 代理池   │ │ 浏览器指纹伪装 │  │
│  └──────────┘ └──────────┘ └──────────┘ └───────────────┘  │
└─────────────────────────────────────────────────────────────┘
         ▲
         │ HTTP
         ▼
┌─────────────────────────────────────────────────────────────┐
│                    闲鱼 (goofish.com)                        │
└─────────────────────────────────────────────────────────────┘
```

---

## 项目结构

```
goofish_collector_project/
├── backend/                          # FastAPI 后端服务
│   ├── main.py                       # 后端入口（uvicorn 启动）
│   ├── worker.py                     # 后台采集任务 Worker
│   ├── database.py                   # SQLAlchemy 引擎 + Session
│   ├── dao/                          # 数据访问层
│   │   ├── shop_dao.py
│   │   ├── item_dao.py
│   │   ├── snapshot_dao.py
│   │   ├── item_record_dao.py
│   │   ├── collect_task_dao.py
│   │   ├── shop_link_dao.py
│   │   ├── item_link_dao.py
│   │   ├── group_dao.py
│   │   └── manual_item_dao.py
│   ├── models/                       # SQLAlchemy ORM 模型
│   │   ├── base.py                   # 声明基类
│   │   ├── shop.py                   # 店铺
│   │   ├── item.py                   # 商品
│   │   ├── snapshot.py               # 快照
│   │   ├── item_record.py            # 商品记录
│   │   ├── collect_task.py           # 采集任务
│   │   ├── shop_group.py / item_group.py  # 分组
│   │   ├── shop_batch.py
│   │   ├── link.py                   # 店铺链接/商品链接
│   │   ├── manual_item.py            # 手动采集商品
│   │   ├── manual_item_record.py
│   │   ├── app_setting.py            # 应用设置
│   │   └── user.py                   # 用户
│   ├── routers/                      # API 路由
│   │   ├── collect.py                # 采集相关接口
│   │   ├── analysis.py               # 数据分析接口
│   │   ├── analytics_items.py        # 商品分析接口
│   │   ├── shops.py                  # 店铺 CRUD
│   │   ├── shop_groups.py            # 店铺分组
│   │   ├── item_groups.py            # 商品分组
│   │   ├── settings.py               # 系统设置
│   │   └── utils.py                  # 工具接口
│   ├── schemas/                      # Pydantic 数据模型
│   ├── services/                     # 业务逻辑层
│   │   ├── analysis_service.py       # 分析服务（含缓存）
│   │   ├── collect_service.py        # 采集任务服务
│   │   └── group_service.py          # 分组服务
│   └── cache/                        # 缓存文件
├── frontend_new/                     # Vue 3 前端 SPA
│   ├── index.html
│   ├── vite.config.ts                # Vite 配置 + 代理
│   ├── tsconfig.json
│   ├── package.json
│   ├── src/
│   │   ├── main.ts                   # 应用入口
│   │   ├── App.vue                   # 根组件
│   │   ├── router/index.ts           # 路由配置
│   │   ├── stores/                   # Pinia 状态管理
│   │   │   ├── analysis.ts           # 分析数据
│   │   │   ├── collect.ts            # 采集任务
│   │   │   ├── auth.ts               # 认证
│   │   │   ├── theme.ts              # 主题
│   │   │   └── itemCart.ts           # 商品购物车
│   │   ├── api/                      # API 客户端 (axios)
│   │   │   ├── http.ts               # axios 实例 + 拦截器
│   │   │   ├── types.ts              # 类型定义
│   │   │   ├── collect.ts
│   │   │   ├── analysis.ts
│   │   │   ├── shops.ts
│   │   │   ├── shop-groups.ts
│   │   │   ├── shop-batch.ts
│   │   │   ├── item-groups.ts
│   │   │   ├── analytics-items.ts
│   │   │   └── settings.ts
│   │   ├── views/                    # 页面组件
│   │   │   ├── analytics/            # 数据分析
│   │   │   │   ├── AnalyticsShops.vue    # 店铺分析
│   │   │   │   └── AnalyticsItems.vue    # 商品分析
│   │   │   ├── collect/              # 数据采集
│   │   │   │   ├── CollectShops.vue      # 店铺采集
│   │   │   │   └── CollectItems.vue      # 商品采集
│   │   │   ├── settings/SettingsIndex.vue  # 设置
│   │   │   └── utils/LinkConverter.vue     # 短链接转换
│   │   ├── components/               # 可复用组件
│   │   │   ├── common/               # 通用组件
│   │   │   └── shop/                 # 店铺相关组件
│   │   └── styles/                   # 全局样式
│   │       ├── _variables.scss        # 设计 Token
│   │       └── index.scss            # 全局样式 + 暗黑主题
│   └── public/
├── goofish_collector/                # 闲鱼采集引擎 (Python)
│   ├── main.py                       # 采集入口（两阶段）
│   ├── pipeline.py                   # 采集流程编排
│   ├── config.py                     # YAML 配置加载
│   ├── config/config.yaml            # ⚙️ 采集配置文件
│   ├── collector/                    # 采集核心
│   │   ├── engine.py                 # GoofishCollector 主类
│   │   ├── shop.py                   # 店铺采集 Mixin
│   │   ├── item.py                   # 商品采集 Mixin
│   │   ├── detector.py               # 反爬降级检测 Mixin
│   │   ├── parser.py                 # 页面解析 Mixin
│   │   └── constants.py              # DOM 选择器、状态枚举
│   ├── proxy/                        # 代理 IP 模块
│   │   ├── pool.py                   # 代理池管理器
│   │   ├── provider.py               # 代理提供者（抽象/API/静态）
│   │   └── fingerprint.py            # 浏览器指纹伪装
│   ├── input/                        # 输入读取
│   │   ├── excel_reader.py           # Excel 店铺列表读取
│   │   └── db_reader.py              # 数据库链接读取
│   ├── storage/                      # 数据存储
│   │   ├── db_storage.py             # 数据库写入
│   │   ├── item_url_storage.py       # URL 缓存
│   │   └── manual_item_storage.py    # 手动采集存储
│   └── utils/                        # 工具函数
│       ├── helpers.py                # ID 提取、时间格式化
│       └── logger.py                 # 日志模块
├── shared/                           # 共享模块
│   ├── __init__.py
│   └── database.py                   # 采集器+后端共享的 SQLite DAO
├── scripts/                          # 运维脚本
│   ├── backfill_task_id.py           # 回填 task_id
│   └── migrate_orphan_snapshots.py   # 迁移孤立快照
├── tests/                            # 测试套件
│   ├── backend/                      # 后端 API/DAO/Service 测试
│   ├── collector/                    # 采集器测试
│   ├── integration/                  # 集成测试
│   ├── unit/                         # 单元测试
│   └── e2e/                          # 端到端测试
├── database/                         # SQLite 数据库文件
│   └── goofish.db                    # 主数据库
├── browser_profile/                  # Playwright 浏览器用户数据
├── cache/                            # URL 缓存文件
└── .gitignore
```

---

## 技术栈

### 后端 (Backend)

| 组件            | 技术                            |
| --------------- | ------------------------------- |
| Web 框架        | FastAPI 0.115+                  |
| ASGI 服务器     | Uvicorn                         |
| ORM             | SQLAlchemy 2.0                  |
| 数据库          | SQLite 3                        |
| 数据校验        | Pydantic v2                     |
| CORS            | FastAPI CORSMiddleware          |

### 前端 (Frontend)

| 组件            | 技术                                   |
| --------------- | -------------------------------------- |
| 框架            | Vue 3 (Composition API)                |
| 语言            | TypeScript 5.6                         |
| 构建工具        | Vite 5                                 |
| UI 库           | Element Plus 2.8                       |
| 状态管理        | Pinia 2                                |
| 路由            | Vue Router 4                           |
| 图表            | ECharts 5 + vue-echarts 7              |
| HTTP 客户端     | Axios 1.7                              |
| CSS 预处理      | Sass/SCSS                              |
| 测试            | Vitest + @vue/test-utils + jsdom       |
| 静态分析        | ESLint + Prettier + vue-tsc            |
| Mock 数据       | MSW (Mock Service Worker)              |

### 采集引擎 (Collector)

| 组件               | 技术                        |
| ------------------ | --------------------------- |
| 浏览器自动化       | Playwright 1.49 (Chromium)  |
| 浏览器伪装         | playwright-stealth          |
| 配置管理           | PyYAML                      |
| Excel 读取         | openpyxl / pandas           |
| 代理 IP            | 自研 ProxyPool              |

---

## 前置要求

| 依赖               | 版本要求     | 用途                     |
| ------------------ | ------------ | ------------------------ |
| Python             | ≥ 3.10       | 后端 + 采集引擎          |
| Node.js            | ≥ 18         | 前端构建与开发            |
| npm / pnpm / yarn  | ≥ 8          | 前端包管理                |
| Chromium           | (自动安装)   | Playwright 浏览器         |

---

## 快速启动

### 1. 后端 API 服务

```bash
# 1. 创建 Python 虚拟环境（项目根目录）
python -m venv .venv

# 2. 激活虚拟环境
# Windows:
.venv\Scripts\activate
# macOS / Linux:
source .venv/bin/activate

# 3. 安装后端依赖（注意：backend 目录下没有独立的 requirements.txt，
#    依赖直接写在 backend/main.py 中，需要手动安装以下包）
pip install fastapi uvicorn[standard] sqlalchemy pydantic

# 4. 启动后端服务
cd backend
python main.py
```

服务将在 `http://localhost:8765` 启动，Swagger 文档访问 `http://localhost:8765/docs`。

> 首次启动自动创建 `database/goofish.db` 及所有表结构。

### 2. 前端 Web 界面

```bash
# 1. 进入前端目录
cd frontend_new

# 2. 安装依赖
npm install
# 或使用 pnpm: pnpm install
# 或使用 yarn: yarn install

# 3. 启动开发服务器
npm run dev
```

前端将在 `http://localhost:5173` 启动，已配置 `/api` 代理到后端 `http://localhost:8765`。

**构建生产版本：**

```bash
npm run build    # 输出到 dist/
npm run preview  # 本地预览构建产物
```

### 3. 采集系统

采集引擎可以独立运行，也可以由后端 Worker 调度。

```bash
# 1. 安装采集器依赖
cd goofish_collector
pip install -r requirements.txt

# 2. 安装 Playwright Chromium 浏览器
playwright install chromium

# 3. 修改配置
# 编辑 config/config.yaml：
#   - 设置 headless: false（开发调试）/ true（生产）
#   - 填写 input.excel_path 指向你的店铺 Excel 文件
#   - 配置 proxy 代理（如需要）

# 4. 全量运行（提取链接 + 采集详情）
python main.py

# 仅提取商品链接（阶段1）
python main.py --urls-only

# 仅采集商品详情（阶段2，需先运行 --urls-only）
python main.py --items-only

# 指定并行数
python main.py --parallel 5 --items-only
```

#### 采集流程说明

采集采用**两阶段模式**：

1. **Phase 1 — 商品链接提取**：打开每个店铺主页，滚动加载商品列表，提取所有在售商品的 URL，保存到缓存
2. **Phase 2 — 商品详情采集**：逐一打开商品详情页，采集标题、想要数(wanCount)、浏览数(viewCount)等数据，写入数据库

支持多线程并行采集（`phase1_workers` / `phase2_workers` 配置），配合代理池使用效果最佳。

### 4. 后台 Worker（可选）

Worker 进程轮询 `collect_tasks` 表中的待处理任务，自动执行采集。

```bash
# 启动 Worker（确保已在虚拟环境中）
python backend/worker.py

# 通过环境变量自定义
WORKER_POLL_SEC=2                  # 轮询间隔（秒），默认 2
GOOFISH_CONFIG_PATH=...            # 采集配置路径
BACKEND_URL=http://localhost:8765   # 后端地址
```

Worker 会：
- 启动时自动重置卡在 `running` 状态的残留任务 → `failed`
- 支持单店铺、批量店铺、单商品、批量商品四种任务类型
- 采集完成后自动删除 shop_link 记录（队列消耗）
- 采集完成后通知后端清空分析缓存

---

## 配置说明

### 采集配置 (config.yaml)

采集引擎全部可调参数集中在 `goofish_collector/config/config.yaml`，修改后无需改代码。

```yaml
# ==================== 浏览器参数 ====================
browser:
  headless: false            # 是否无头模式（false=可见窗口，方便调试）
  slow_mo_ms: 0              # 操作间延迟（毫秒）
  timeout_ms: 8000           # 页面超时（毫秒）
  user_data_dir: "./browser_profile"  # 用户数据目录（持久化登录态）

# ==================== Excel 输入 ====================
input:
  excel_path: "data/闲鱼虚拟，对标店铺.xlsx"   # 店铺 Excel 路径
  sheet_name: "运营店铺"         # 工作表名称
  link_column: "店铺链接"        # 店铺 URL 列名

# ==================== 采集行为 ====================
collector:
  scan_limit: 10             # 每店最多采集商品数（0=不限）
  collect_detail: true       # 是否进入详情页采集
  shop_retry_count: 2        # 店铺加载失败重试次数
  scroll_pause_ms: 300       # 滚动后等待（毫秒）
  detail_interval_ms: 20     # 商品详情间间隔（毫秒）
  retry_count: 2             # 单个商品失败重试次数
  antiscrap_poll_timeout_s: 10  # 反爬降级检测超时

# ==================== 代理 IP ====================
proxy:
  enabled: true              # 是否启用代理池
  api_urls:                  # API 动态提取（推荐）
    - "https://api.proxy.com/..."
  proxy_list: []             # 静态 IP 列表（备用）
  max_use_per_ip: 999        # 单 IP 最多使用次数
  proxy_retry_per_item: 3    # 每商品最多试几个 IP
  phase1_workers: 3          # 阶段1 并行数
  phase2_workers: 3          # 阶段2 并行数
```

**注意**：配置中的代理 API Key（`key=3h5akmnjip58t`）是示例值，请替换为你自己的代理服务凭据。推荐服务商：极客IP、快代理、芝麻HTTP 等。

### 后端配置

后端通过环境变量配置：

| 环境变量            | 默认值                                 | 说明                     |
| ------------------- | -------------------------------------- | ------------------------ |
| `GOOFISH_DB_PATH`   | `database/goofish.db`                  | SQLite 数据库路径        |
| `GOOFISH_CONFIG_PATH` | `goofish_collector/config/config.yaml` | 采集器配置文件路径       |
| `BACKEND_URL`       | `http://localhost:8765`                | 后端地址（Worker使用）   |
| `WORKER_POLL_SEC`   | `2`                                    | Worker 轮询间隔（秒）    |

### 前端配置 (vite.config.ts)

```typescript
// frontend_new/vite.config.ts
server: {
  port: 5173,                          // 开发服务器端口
  proxy: {
    '/api': {
      target: 'http://localhost:8765',  // 后端地址
      changeOrigin: true,
    },
  },
},
```

---

## API 文档

启动后端后，自动生成 Swagger 文档：`http://localhost:8765/docs`

### 主要 API 端点

| 前缀                   | 路由                      | 说明                     |
| ---------------------- | ------------------------- | ------------------------ |
| `GET /api/health`      | —                         | 健康检查                 |
| `GET /api/analysis`    | —                         | 获取分析数据（含缓存）   |
| `POST /api/analysis/invalidate` | —                | 清空分析缓存             |
| `GET /api/analysis/raw` | —                        | 获取原始分析数据         |
| `POST /api/collect/shop` | —                       | 创建店铺采集任务         |
| `POST /api/collect/item` | —                       | 创建商品采集任务         |
| `POST /api/collect/batch-shops` | —               | 批量店铺采集             |
| `POST /api/collect/batch-items` | —               | 批量商品采集             |
| `GET /api/collect/task/{task_id}` | —            | 查询任务状态             |
| `GET /api/collect/shop-links` | —               | 店铺链接列表             |
| `GET /api/collect/item-links` | —               | 商品链接列表             |
| `GET /api/shops`       | —                         | 店铺列表                 |
| `PATCH /api/shops/{id}/name` | —                  | 修改店铺名称             |
| `DELETE /api/shops/{id}` | —                       | 删除店铺                 |
| `GET /api/shop-groups` | —                         | 店铺分组列表             |
| `POST /api/shop-groups` | —                        | 创建/更新分组            |
| `GET /api/settings`    | —                         | 获取系统设置             |
| `POST /api/settings`   | —                         | 保存系统设置             |

---

## 前端界面

前端 SPA 包含以下核心页面：

### 📊 数据分析

| 页面                        | 路由                    | 功能                                   |
| --------------------------- | ----------------------- | -------------------------------------- |
| **店铺分析**                | `/analytics/shops`      | 店铺列表、数据概览、按分组/关键词筛选  |
| **商品分析**                | `/analytics/items`      | 商品详情、历史趋势折线图、记录时间线   |

### 📡 数据采集

| 页面           | 路由                 | 功能                          |
| -------------- | -------------------- | ----------------------------- |
| **店铺采集**   | `/collect/shops`     | 添加店铺链接、触发采集、查看状态 |
| **商品采集**   | `/collect/items`     | 添加商品链接、单条采集、批量采集 |

### ⚙️ 其他

| 页面             | 路由                 | 功能                |
| ---------------- | -------------------- | ------------------- |
| **设置**         | `/settings`          | 默认采集限制等系统设置 |
| **短链接转换**   | `/utils/link-converter` | 闲鱼短链接解析    |

---

## 数据模型

```mermaid
erDiagram
    Shop ||--o{ Snapshot : has
    Shop ||--o{ Item : contains
    Snapshot ||--o{ ItemRecord : records
    Item ||--o{ ItemRecord : tracked_in
    
    Shop {
        string shop_key PK
        string shop_identity
        string shop_url
        string shop_name
        int on_sale_count
        int scan_limit
        int group_id FK
        bool is_current_batch
    }
    
    Snapshot {
        int id PK
        string snapshot_id UK
        string shop_key FK
        string captured_at
        string scan_status
        int item_count
        int on_sale_count
        string task_id
    }
    
    Item {
        int id PK
        string item_id UK
        string item_key
        string item_url
        string title
        int want_count
        int view_count
        string shop_key FK
        int group_id FK
    }
    
    ItemRecord {
        int id PK
        string snapshot_id FK
        string item_id FK
        string captured_at
        int want_count
        int view_count
        int want_delta
        int view_delta
    }
    
    ShopGroup ||--o{ Shop : groups
    ShopGroup {
        int id PK
        string name UK
    }
    
    ItemGroup ||--o{ Item : groups
    ItemGroup {
        int id PK
        string name UK
    }
    
    CollectTask {
        int id PK
        string task_id UK
        string target_kind
        string target_id
        string payload
        string status
        int progress
        string message
    }
    
    ManualItem {
        string item_id PK
        string item_url
        string title
        int want_count
        int view_count
        bool is_current_batch
        int group_id
    }
    
    ManualItemRecord {
        int id PK
        string item_id FK
        string captured_at
        int want_count
        int view_count
        int want_delta
        int view_delta
    }
```

核心表：

| 表名                | 说明                         | 关键字段                              |
| ------------------- | ---------------------------- | ------------------------------------- |
| `shops`             | 店铺信息                     | shop_key(URL), shop_name, group_id    |
| `items`             | 商品信息                     | item_id, title, want_count, view_count |
| `snapshots`         | 采集快照（每次采集一条记录） | shop_key, captured_at, scan_status    |
| `item_records`      | 商品快照记录（含变化量）     | item_id, snapshot_id, want_delta      |
| `shop_groups`       | 店铺分组                     | name                                  |
| `item_groups`       | 商品分组                     | name                                  |
| `collect_tasks`     | 采集任务队列                 | target_kind, status, progress         |
| `shop_links`        | 待采集店铺链接队列           | url, last_status                      |
| `item_links`        | 待采集商品链接队列           | url, last_status                      |
| `manual_items`      | 手动采集的商品               | item_id, want_count, view_count       |
| `manual_item_records` | 手动采集商品的历史记录     | item_id, captured_at, delta           |
| `app_settings`      | 系统设置键值对               | key, value                            |

---

## Docker 部署

项目支持 Docker 容器化部署。Dockerfile 和 docker-compose.yml 可参考 `.claude/worktrees/` 目录下的示例配置：

```bash
# 示例路径
.claude/worktrees/agent-xxxx/backend.Dockerfile
.claude/worktrees/agent-xxxx/frontend.Dockerfile
.claude/worktrees/agent-xxxx/docker-compose.yml
```

### 构建后端镜像

```dockerfile
FROM python:3.11-slim
WORKDIR /app
COPY backend/ ./backend/
COPY shared/ ./shared/
RUN pip install fastapi uvicorn sqlalchemy pydantic
EXPOSE 8765
CMD ["uvicorn", "backend.main:app", "--host", "0.0.0.0", "--port", "8765"]
```

### 构建前端镜像

```dockerfile
FROM node:20-alpine AS build
WORKDIR /app
COPY frontend_new/ .
RUN npm install && npm run build

FROM nginx:alpine
COPY --from=build /app/dist /usr/share/nginx/html
COPY nginx.conf /etc/nginx/conf.d/default.conf
```

> **注意**：当前根目录无 Dockerfile 和 docker-compose.yml 模板，如需正式 Docker 部署，请参考 `.claude/worktrees/` 中的示例自行编写。

---

## 代理 IP 配置

闲鱼对商品详情页有较强的 IP 风控，推荐使用代理池：

### 方式 A：API 动态提取（推荐）

```yaml
proxy:
  enabled: true
  api_urls:
    - "https://api.proxy-service.com/get?num=1&protocol=1&format=json&key=YOUR_KEY"
  api_protocol: "http"
```

### 方式 B：静态 IP 列表

```yaml
proxy:
  enabled: true
  proxy_list:
    - "http://user:pass@123.45.67.89:8080"
    - "http://111.222.333.444:3128"
```

### 代理池策略

- **max_use_per_ip**: 单个 IP 最多采集几个商品（999 ≈ 不限，用完为止）
- **proxy_retry_per_item**: 单个商品遇到反爬后最多换几个 IP 重试
- 被反爬标记的 IP 自动拉入黑名单，不再复用

---

## 常见问题

### Q: 采集时浏览器窗口一闪而过？

设置 `headless: false` 使窗口可见，便于观察运行状态。正式运行时设为 `true`。

### Q: 采集结果为空/0个商品？

1. 检查 `config.yaml` 中的 `excel_path` 路径是否正确
2. 确认 Excel 的 `link_column` 列名匹配
3. 查看采集日志（`goofish_collector/logs/` 目录）
4. 尝试将 `headless` 设为 `false` 调试
5. 检查网络和代理配置

### Q: 商品详情页出现"为你推荐"骨架屏？

这是闲鱼的反爬降级机制。配置代理池后会自动换 IP 重试。可调大 `proxy_retry_per_item` 增加重试次数。

### Q: 如何手动登录闲鱼？

1. 设置 `headless: false`
2. 运行 `python main.py`
3. 在弹出的浏览器窗口中扫码/登录
4. 关闭浏览器（登录态保存到 `browser_profile/`）
5. 后续运行可复用登录态

### Q: 前端页面白屏/接口报错？

1. 确认后端已启动 (`http://localhost:8765/api/health` 应返回 `{"status":"ok"}`)
2. 检查前端代理配置是否正确
3. 查看浏览器开发者工具 Network 面板

### Q: 数据库文件在哪？

默认位置：`database/goofish.db`。可通过环境变量 `GOOFISH_DB_PATH` 自定义。

### Q: 如何清空数据？

删除 `database/goofish.db` 文件，重新启动后端即可自动创建空白数据库。

---

## 开发指南

### 编码规范

- **Python**: 遵循 PEP 8，变量/函数 `snake_case`，类名 `PascalCase`，常量 `UPPER_CASE`
- **TypeScript/Vue**: 遵循 ESLint + Prettier 配置，组件名 PascalCase
- **JSON 字段**: 统一使用 `camelCase`

### 运行测试

```bash
# 后端测试
cd tests
python -m pytest backend/ -v

# 前端测试
cd frontend_new
npm run test

# 带 UI 的测试报告
npm run test:ui
```

### 代码检查

```bash
# 前端 lint
cd frontend_new
npm run lint
npm run format
```

### 前端开发

```bash
cd frontend_new
npm run dev        # 启动开发服务器（HMR）
npm run typecheck  # TypeScript 类型检查（vue-tsc --noEmit）
```

### 关键设计决策

1. **两阶段采集**：商品链接提取（轻量）与详情采集（重量）分离，避免单店失败影响全局；支持并行
2. **共享数据库**：采集器与后端共用同一 SQLite 文件，无需中间数据传输
3. **快照追加**：每次采集追加新快照，保留历史数据，支持趋势分析
4. **任务队列**：通过 `collect_tasks` 表实现异步任务调度，Worker 进程独立轮询
5. **分析缓存**：`analysis_service.py` 内含内存缓存，通过 `/api/analysis/invalidate` 失效
6. **浏览器指纹伪装**：随机 User-Agent、窗口分辨率，隐藏 webdriver 标记，降低自动化检测概率

### 数据流

```
Excel 店铺列表
    │
    ▼
Phase 1: 提取商品链接 ──→ item_urls.json (缓存)
    │
    ▼
Phase 2: 采集商品详情 ──→ SQLite (database/goofish.db)
    │                        │
    ▼                        ▼
Worker 调度             FastAPI 查询
    │                        │
    ▼                        ▼
Playwright 自动化        Vue 前端展示
```

---

## License

本项目为内部工具，仅供学习研究使用。使用本工具时请遵守闲鱼平台的使用条款和相关法律法规。

---

> **更多帮助**：请提交 Issue 或联系项目维护者。
