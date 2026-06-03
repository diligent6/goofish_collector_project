"""
闲鱼店铺商品历史快照采集 — 两阶段模式。

用法:
    python main.py                          全量：提取链接 + 采集详情（直接写入数据库）
    python main.py --urls-only              只提取链接
    python main.py --items-only             只采集详情
    python main.py --items-only --parallel 5  5路并行
"""

from __future__ import annotations

import sys
from pathlib import Path

_THIS_DIR = Path(__file__).resolve().parent
if str(_THIS_DIR) not in sys.path:
    sys.path.insert(0, str(_THIS_DIR))

from utils import Logger
from playwright.sync_api import sync_playwright

from collector.engine import GoofishCollector
from config import ConfigManager
from input import ExcelShopReader
from proxy.fingerprint import random_launch_args
from storage.item_url_storage import ItemUrlStorage
from pipeline import create_proxy_pool, parse_args, run_phase1, run_phase2, run_full


def main() -> None:
    logger = Logger()
    logger.start()

    mode, workers = parse_args()
    cfg = ConfigManager.load("config/config.yaml")

    reader = ExcelShopReader(
        excel_path=cfg.resolve_path(cfg.input["excel_path"]),
        sheet_name=cfg.input.get("sheet_name") or None,
        link_column=cfg.input["link_column"],
    )

    from storage.db_storage import DbStorage
    storage = DbStorage()

    shop_urls = reader.load_shop_urls()
    browser_config = cfg.browser
    collector_config = cfg.collector
    runtime_config = cfg.runtime
    proxy_config = cfg.proxy
    proxy_pool = create_proxy_pool(proxy_config)

    if workers == 1:
        seg = {"urls": "phase1_workers", "items": "phase2_workers"}.get(mode, "phase2_workers")
        workers = int(proxy_config.get(seg, 3 if mode != "urls" else 1))

    with sync_playwright() as pw:
        browser = pw.chromium.launch(
            headless=bool(browser_config.get("headless", False)),
            slow_mo=int(browser_config.get("slow_mo_ms", 0)),
            args=random_launch_args(),
        )
        ctx = browser.new_context(viewport={"width": 1400, "height": 900})
        ctx.set_default_timeout(int(browser_config.get("timeout_ms", 30000)))

        collector = GoofishCollector(
            context=ctx, config=collector_config,
            browser=browser if proxy_pool else None, proxy_pool=proxy_pool,
            page_timeout_ms=int(browser_config.get("timeout_ms", 10000)),
        )
        if proxy_pool:
            collector._proxy_retry_per_item = int(proxy_config.get("proxy_retry_per_item", 3))

        try:
            pt = int(browser_config.get("timeout_ms", 10000))
            pr = int(proxy_config.get("proxy_retry_per_item", 3))
            if mode == "full":
                run_full(collector, storage, shop_urls,
                         browser_config, runtime_config, proxy_pool,
                         browser=browser, collector_config=collector_config,
                         page_timeout_ms=pt, proxy_retry_per_item=pr, proxy_config=proxy_config)
            elif mode == "urls":
                run_phase1(collector, shop_urls, ItemUrlStorage(), workers=workers)
            elif mode == "items":
                run_phase2(collector, storage, ItemUrlStorage(),
                           runtime_config, proxy_pool, workers=workers, browser=browser,
                           collector_config=collector_config, page_timeout_ms=pt,
                           proxy_retry_per_item=pr, proxy_config=proxy_config)
        finally:
            if proxy_pool:
                collector._close_item_context()
            ctx.close()

    print(f"\n📝 日志已保存: {logger.filepath}")
    logger.close()

if __name__ == "__main__":
    main()
