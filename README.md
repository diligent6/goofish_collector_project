# 闲鱼商品监控系统

基于 Playwright 的闲鱼店铺商品历史快照采集与可视化分析系统，支持多店铺管理、代理 IP 池、并行采集，数据通过 FastAPI 后端 + Vue 3 前端展示。

---

## 项目结构

```
goofish_collector_project/
├── goofish_collector/          # 采集器（Python + Playwright）
│   ├── main.py                 # 入口，解析参数，启动采集
│   ├── pipeline.py             # 流水线编排（阶段1/2/全量，并行调度）
│   ├── config.py               # 配置加载（YAML + 环境变量）
│   ├── config/
│   │   ├── config.yaml         # 所有可调参数
│   │   └── .env.example        # 环境变量示例
│   ├── collector/
│   │   ├── engine.py           # GoofishCollector 主类（mixin 组合）
│   │   ├── shop.py             # ShopMixin：店铺页滚动、链接提取
│   │   ├── item.py             # ItemMixin：商品详情采集
│   │   ├── detector.py         # DetectorMixin：反爬检测
│   │   ├── parser.py           # ParserMixin：页面数据解析
│   │   └── constants.py        # 状态常量
│   ├── proxy/
│   │   ├── pool.py             # ProxyPool：代理池管理
│   │   ├── provider.py         # ApiProxyProvider / StaticProxyProvider
│   │   └── fingerprint.py      # 随机浏览器指纹参数
│   ├── input/
│   │   └── excel_reader.py     # 从 Excel 读取店铺链接
│   ├── storage/
│   │   ├── db_storage.py       # 写入 SQLite（通过 shared/database.py）
│   │   └── item_url_storage.py # 阶段1中间文件（cache/item_urls.json）
│   └── utils/
│       ├── helpers.py          # URL 解析、时间工具
│       └── logger.py           # 日志（控制台 + 文件）
│
├── backend/                    # API 服务（FastAPI）
│   ├── main.py                 # FastAPI 应用入口，端口 8765
│   ├── database.py             # SQLAlchemy session 管理
│   ├── routers/
│   │   ├── analysis.py         # GET /api/analysis  聚合数据
│   │   ├── shops.py            # 店铺 CRUD
│   │   ├── groups.py           # 分组管理
│   │   └── ingest.py           # 手动触发采集
│   ├── services/               # 业务逻辑层
│   ├── dao/                    # 数据访问层
│   ├── models/                 # SQLAlchemy ORM 模型
│   ├── schemas/                # Pydantic 请求/响应模型
│   └── requirements.txt
│
├── frontend/                   # 可视化前端（Vue 3 + Vite）
│   ├── src/
│   │   ├── views/Dashboard.vue # 主页面（三栏布局）
│   │   ├── components/
│   │   │   ├── ShopHero.vue    # 顶部店铺统计卡片
│   │   │   ├── ShopList.vue    # 左栏：店铺列表
│   │   │   ├── ItemList.vue    # 中栏：商品列表（可排序）
│   │   │   ├── ItemDetail.vue  # 右栏：商品详情 + 趋势图
│   │   │   ├── GroupManager.vue# 分组管理弹窗
│   │   │   └── RecordsModal.vue# 历史记录全屏弹窗
│   │   ├── stores/analysis.js  # Pinia 全局状态
│   │   └── api/index.js        # API 请求封装
│   └── package.json
│
├── shared/
│   └── database.py             # SQLite schema + DAO（采集器和后端共用）
│
├── database/
│   └── goofish.db              # SQLite 数据库（运行时生成）
│
├── docker-compose.yml          # 容器化部署
├── backend.Dockerfile
├── frontend.Dockerfile
└── nginx.conf
```

---

## 数据库结构

```
shops           店铺基本信息（shop_key 唯一标识）
snapshots       每次采集快照（关联 shop_key）
items           商品基本信息（item_id 唯一标识）
item_records    每次快照的商品数据（want_count / view_count / delta）
shop_groups     分组定义
shop_group_assign  店铺-分组关联
```

采集器和后端共用 `shared/database.py`，直接读写同一个 `database/goofish.db`。

---

## 快速开始

### 1. 采集器

```bash
cd goofish_collector
pip install -r requirements.txt
playwright install chromium

# 复制并填写环境变量（代理 API key 等）
cp config/.env.example .env

# 全量采集（提取链接 + 采集详情）
python main.py

# 只提取店铺商品链接（阶段1）
python main.py --urls-only

# 只采集商品详情（阶段2，需先跑阶段1）
python main.py --items-only

# 并行采集（5路）
python main.py --items-only --parallel 5
```

### 2. 后端

```bash
cd backend
pip install -r requirements.txt
python main.py
# API 文档：http://localhost:8765/docs
```

### 3. 前端

```bash
cd frontend
npm install
npm run dev
# 开发服务器：http://localhost:5173
```

### 4. Docker 一键部署

```bash
docker-compose up -d
# 前端：http://localhost
# 后端：http://localhost:8765
```

---

## 采集配置（config/config.yaml）

| 参数 | 说明 | 默认值 |
|------|------|--------|
| `browser.headless` | 无头模式（服务器用 true） | `false` |
| `browser.timeout_ms` | 页面操作超时（毫秒） | `8000` |
| `collector.scan_limit` | 单店最多采集商品数，0=全部 | `30` |
| `collector.detail_interval_ms` | 商品详情采集间隔（毫秒） | `20` |
| `collector.shop_filter_on_sale` | 只采集在售商品 | `true` |
| `proxy.enabled` | 启用代理 IP 池 | `true` |
| `proxy.api_urls` | 代理 API 地址列表 | - |
| `proxy.max_use_per_ip` | 单 IP 最多使用次数 | `999` |
| `proxy.phase2_workers` | 阶段2并行路数 | `3` |

环境变量 `GOOFISH_PROXY_KEY` 用于代理 API 鉴权，在 `.env` 中配置。

---

## 采集流程

```
Excel 店铺链接
      │
      ▼
  阶段1：店铺页滚动提取商品 URL
  （支持并行，结果缓存到 cache/item_urls.json）
      │
      ▼
  阶段2：逐个打开商品详情页
  采集 title / wantCount / viewCount
  （支持代理池 + 并行，反爬自动换 IP）
      │
      ▼
  写入 SQLite（shops / snapshots / items / item_records）
  自动计算 want_delta / view_delta
```

---

## 前端功能

- **三栏布局**：店铺列表 → 商品列表 → 商品详情
- **店铺 Hero 卡片**：总想要数、总浏览数及最新增量
- **商品列表排序**：按想要增量 / 浏览增量 / 总数 / 询单率
- **趋势图**：增量模式 / 累计模式，最近7次 / 全部
- **历史记录表**：全屏弹窗查看完整快照记录
- **分组管理**：自定义店铺分组，按组筛选
- **导入 / 导出**：JSON 格式数据备份与恢复
- **暗色模式**：一键切换

---

## 代理 IP 说明

闲鱼对商品详情页有 IP 风控，建议启用代理池：

- **推荐**：极客IP、快代理等按量付费 API（配置 `proxy.api_urls`）
- **备用**：静态 IP 列表（配置 `proxy.proxy_list`）
- 反爬检测到降级时自动换 IP 重试，最多重试 `proxy_retry_per_item` 次
- 采集完成后输出 IP 质量报告（成功率、拉黑率、平均存活商品数）

---

## 技术栈

| 层 | 技术 |
|----|------|
| 采集 | Python 3.10+、Playwright、pandas、openpyxl |
| 后端 | FastAPI、SQLAlchemy、SQLite、uvicorn |
| 前端 | Vue 3、Vite、Pinia、Chart.js、Vuetify |
| 部署 | Docker Compose、nginx |
