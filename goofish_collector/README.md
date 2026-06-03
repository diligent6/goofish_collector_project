# Goofish Collector

闲鱼 / Goofish 店铺商品历史快照采集系统。

## 功能

- 从 Excel 读取店铺链接
- 逐个进入店铺主页
- 滚动加载商品列表
- 进入商品详情页采集商品信息
- 按店铺追加 snapshot
- 输出指定 JSON 结构

## 安装

```bash
pip install -r requirements.txt
playwright install chromium
```

## 配置

修改 `config.yaml`。

常用参数：

```yaml
collector:
  scan_limit: 0
  detail_interval_ms: 150
```

- `scan_limit: 0` 表示全部采集
- `scan_limit: 20` 表示只采前 20 个商品
- `detail_interval_ms` 控制商品详情页采集间隔

## 运行

```bash
python main.py
```

## 数据可视化

采集完成后，启动分析面板（读取 `output/goofish_data.json`）：

```bash
python -m analyzer.server
```

浏览器打开：http://127.0.0.1:8765

功能概览：

- 店铺列表 / 商品列表三栏布局
- 店铺总想要、总浏览及较前次变化
- 单商品想要 / 浏览趋势折线图
- 时间记录表（含每次快照新增）
- 导入 / 导出 JSON、刷新数据

指定其它数据文件：

```bash
python -m analyzer.server path/to/goofish_data.json
```

## 命名规范

- Python 变量和函数：`snake_case`
- Python 类名：`PascalCase`
- Python 常量：`UPPER_CASE`
- JSON 字段：`camelCase`
