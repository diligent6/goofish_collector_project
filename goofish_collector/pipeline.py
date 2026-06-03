"""Collection pipeline orchestration."""

from __future__ import annotations

import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from threading import Lock as TLock
from typing import Any

from playwright.sync_api import sync_playwright

from collector.engine import GoofishCollector
from proxy import ApiProxyProvider, MultiApiProxyProvider, ProxyPool, StaticProxyProvider
from proxy.fingerprint import random_launch_args
from storage.item_url_storage import ItemUrlStorage
from storage.manual_item_storage import ManualItemStorage
from utils import beijing_now_iso, extract_item_id, extract_user_id
from utils.logger import logger


def create_proxy_pool(proxy_config: dict) -> ProxyPool | None:
    if not proxy_config.get("enabled", False):
        return None

    api_url = proxy_config.get("api_url", "").strip()
    api_urls = proxy_config.get("api_urls", [])
    proxy_list = proxy_config.get("proxy_list", [])

    if api_urls:
        protocol = proxy_config.get("api_protocol", "http")
        provider = MultiApiProxyProvider(api_urls=api_urls, protocol=protocol)
        pool = ProxyPool(provider, max_use_per_ip=int(proxy_config.get("max_use_per_ip", 999)))
        label = "unlimited" if pool._max_use_per_ip >= 999 else pool._max_use_per_ip
        logger.info(f"Proxy pool ready (multi API): {len(api_urls)} APIs, max use per IP={label}")
        return pool

    if api_url:
        protocol = proxy_config.get("api_protocol", "http")
        provider = ApiProxyProvider(api_url=api_url, protocol=protocol)
        pool = ProxyPool(provider, max_use_per_ip=int(proxy_config.get("max_use_per_ip", 999)))
        label = "unlimited" if pool._max_use_per_ip >= 999 else pool._max_use_per_ip
        logger.info(f"Proxy pool ready (API): {api_url[:60]}..., max use per IP={label}")
        return pool

    if proxy_list:
        provider = StaticProxyProvider(proxy_list)
        pool = ProxyPool(provider, max_use_per_ip=int(proxy_config.get("max_use_per_ip", 1)))
        logger.info(f"Proxy pool ready (static): {len(proxy_list)} IPs, max use per IP={pool._max_use_per_ip}")
        return pool

    logger.warning("proxy.enabled=true but api_url/api_urls/proxy_list are empty; proxy pool disabled")
    return None


def parse_args() -> tuple[str, int]:
    mode = "full"
    workers = 1
    args = sys.argv[1:]
    i = 0
    while i < len(args):
        if args[i] in ("--urls-only", "--items-only"):
            mode = args[i].lstrip("-").replace("-", "_").split("_")[0]
        elif args[i] == "--parallel":
            try:
                workers = int(args[i + 1])
                i += 1
            except (IndexError, ValueError):
                pass
        i += 1
    return mode, workers


def _get_effective_scan_limit(shop_key: str) -> int:
    import sqlite3
    from pathlib import Path
    p = Path(__file__).resolve().parent.parent / "database" / "goofish.db"
    try:
        co = sqlite3.connect(str(p))
        cu = co.cursor()
        cu.execute("SELECT scan_limit FROM shops WHERE shop_key=?", (shop_key,))
        r = cu.fetchone()
        if r and r[0] is not None:
            co.close(); return int(r[0])
        cu.execute("SELECT value FROM app_settings WHERE key=:k", {"k": "default_scan_limit"})
        r = cu.fetchone()
        co.close()
        if r: return int(r[0])
    except:
        pass
    return 0

def _phase1_entry(shop_data: dict[str, Any], item_urls: list[dict[str, Any]]) -> dict[str, Any]:
    snapshot = shop_data.get("snapshots", [{}])[-1]
    return {
        "shopKey": shop_data["shopKey"],
        "shopIdentity": shop_data.get("shopIdentity", ""),
        "shopName": shop_data.get("shopName") or shop_data.get("shopIdentity", ""),
        "shopUrl": shop_data.get("shopUrl", ""),
        "capturedAt": snapshot.get("capturedAt"),
        "scanStatus": snapshot.get("scanStatus"),
        "statusMessage": snapshot.get("statusMessage"),
        "scanLimit": snapshot.get("scanLimit"),
        "detailInterval": snapshot.get("detailInterval", 0),
        "onSaleCount": snapshot.get("onSaleCount", 0),
        "items": item_urls,
    }


def run_phase1(
    collector: GoofishCollector,
    shop_urls: list[str],
    item_url_storage: ItemUrlStorage,
    workers: int = 1,
    browser_config: dict | None = None,
    proxy_pool=None,
    progress_cb=None,
) -> list[dict]:
    total_shops = len(shop_urls)
    phase1_start = time.perf_counter()
    shop_times: list[tuple[str, float]] = []
    browser_config = browser_config or {}
    headless = bool(browser_config.get("headless", False))

    if workers > 1 and total_shops > 1:
        logger.info(f"\nPhase 1 parallel: workers={workers}, shops={total_shops}")
        collector_config = collector.config

        def _worker(shop_url: str, idx: int) -> dict | None:
            pw = sync_playwright().start()
            browser = None
            try:
                logger.thread_info(idx, f"extracting links: {shop_url}")
                start = time.perf_counter()
                browser = pw.chromium.launch(headless=headless, slow_mo=0, args=random_launch_args())
                ctx = browser.new_context(viewport={"width": 1400, "height": 900})
                col = GoofishCollector(
                    context=ctx,
                    config=collector_config,
                    browser=browser if proxy_pool else None,
                    proxy_pool=proxy_pool,
                )
                shop_data = col.collect_shop(shop_url, shop_index=idx + 1, shop_total=total_shops, urls_only=True, scan_limit=_get_effective_scan_limit(shop_url))
                urls = shop_data.pop("_urls_only_items", [])
                name = shop_data.get("shopName") or shop_data.get("shopIdentity", "")
                logger.thread_info(idx, f"{name}: {len(urls)} links ({collector._format_duration(time.perf_counter() - start)})")
                return _phase1_entry(shop_data, urls)
            except Exception as exc:
                logger.error(f"  worker {idx} link extraction failed: {exc}")
                return None
            finally:
                if browser is not None:
                    browser.close()
                pw.stop()

        results: list[dict | None] = [None] * total_shops
        with ThreadPoolExecutor(max_workers=workers) as executor:
            futures = {executor.submit(_worker, shop_urls[i], i): i for i in range(total_shops)}
            done_count = 0
            for future in as_completed(futures):
                done_count += 1
                if progress_cb:
                    progress_cb(int(5 + 25 * done_count / max(total_shops, 1)), f"phase1 links {done_count}/{total_shops}")
                try:
                    results[futures[future]] = future.result()
                except Exception as exc:
                    logger.error(f"  phase1 worker exception: {exc}")

            entries = [item for item in results if item is not None]
            item_url_storage.save_shops(entries)
            total_urls = sum(len(entry.get("items", [])) for entry in entries)
            logger.info(f"\nPhase 1 done: shops={len(entries)}, item_links={total_urls}")
            logger.info(f"  elapsed: {collector._format_duration(time.perf_counter() - phase1_start)}")
            logger.info(f"  cache: {item_url_storage.json_path}")
            return entries

    entries: list[dict] = []
    for index, url in enumerate(shop_urls, 1):
        start = time.perf_counter()
        logger.info(f"[{index}/{total_shops}] extracting shop links: {url}")
        try:
            shop_data = collector.collect_shop(url, shop_index=index, shop_total=total_shops, urls_only=True, scan_limit=_get_effective_scan_limit(url))
            urls = shop_data.pop("_urls_only_items", [])
            name = shop_data.get("shopName") or shop_data.get("shopIdentity", "")
            entries.append(_phase1_entry(shop_data, urls))
            elapsed = time.perf_counter() - start
            shop_times.append((name, elapsed))
            logger.info(f"  {name}: {len(urls)} links ({collector._format_duration(elapsed)})")
        except Exception as exc:
            logger.error(f"  shop link extraction failed: {exc}")
        if progress_cb:
            progress_cb(int(5 + 25 * index / max(total_shops, 1)), f"phase1 links {index}/{total_shops}")

    item_url_storage.save_shops(entries)
    total_elapsed = time.perf_counter() - phase1_start
    total_urls = sum(len(entry.get("items", [])) for entry in entries)
    logger.info(f"\nPhase 1 done: shops={len(entries)}, item_links={total_urls}")
    logger.info(
            f"  elapsed: {collector._format_duration(total_elapsed)} | "
            f"avg/shop: {collector._format_duration(total_elapsed / total_shops) if total_shops else '0'}"
    )
    if shop_times:
        logger.info("  shop timings:")
        for name, elapsed in shop_times:
            logger.info(f"    {name}: {collector._format_duration(elapsed)}")
    logger.info(f"  cache: {item_url_storage.json_path}")
    return entries


def _save_shop_data(storage, shop_data: dict) -> None:
    storage.save_shop_data(shop_data)


def _build_shop_snapshot_data(
    shop_key: str,
    shop_url: str,
    shop_name: str,
    captured_at: str,
    items: list[dict],
    collector_config: dict,
    scan_status: str,
    task_id: str | None = None,
    on_sale_count: int = 0,
) -> dict:
    user_id = extract_user_id(shop_key) or shop_key.split("=")[-1] if "=" in shop_key else shop_key[-20:]
    snapshot = {
            "capturedAt": captured_at,
            "detailInterval": float(collector_config.get("detail_interval_ms", 1500)) / 1000,
            "items": items,
            "scanLimit": str(collector_config.get("scan_limit", 0)),
            "scanStatus": scan_status,
            "snapshotId": f"{captured_at}_{user_id}",
            "onSaleCount": on_sale_count,
    }
    if task_id:
            snapshot["taskId"] = task_id
    return {
            "shopKey": shop_key,
            "shopIdentity": shop_key,
            "shopUrl": shop_url,
            "shopName": shop_name,
            "createdAt": captured_at,
            "updatedAt": captured_at,
            "lastBackupAt": "",
            "lastBackupReminderAt": "",
            "snapshots": [snapshot],
    }


def run_phase2(
    collector: GoofishCollector,
    storage,
    item_url_storage: ItemUrlStorage,
    runtime_config: dict,
    proxy_pool,
    workers: int = 1,
    browser=None,
    collector_config: dict | None = None,
    page_timeout_ms: int = 10000,
    proxy_retry_per_item: int = 3,
    proxy_config: dict | None = None,
    browser_config: dict | None = None,
    task_id: str | None = None,
    progress_cb=None,
) -> None:
    shops = item_url_storage.load_shops()
    total_shops = len(shops)
    if not shops:
            logger.warning("item_urls cache is empty; run phase1 first")
            return

    phase2_start = time.perf_counter()
    collector_config = collector_config or collector.config
    proxy_config = proxy_config or {}
    browser_config = browser_config or {}
    headless = bool(browser_config.get("headless", False))

    if workers > 1 and proxy_pool:
        flat: list[tuple[str, str, str, str]] = []
        shop_meta: dict[str, dict[str, str | int]] = {}
        for shop in shops:
            shop_key = shop["shopKey"]
            shop_meta[shop_key] = {"shopUrl": shop.get("shopUrl", ""), "shopName": shop.get("shopName", ""), "onSaleCount": shop.get("onSaleCount", 0)}
            for item in shop.get("items", []):
                flat.append((shop_key, shop.get("shopUrl", ""), shop.get("shopName", ""), item["itemUrl"]))

        total_items = len(flat)
        logger.info(f"\nPhase 2 parallel: workers={workers}, items={total_items}")
        batch_lock = TLock()
        batch_index = 0
        batch_size = int(proxy_config.get("phase2_batch_size", 3))

        def _next_batch() -> list[tuple[str, str, str, str]]:
            nonlocal batch_index
            with batch_lock:
                start = batch_index
                batch_index += batch_size
            return flat[start:start + batch_size]

        shared_proxy_pool = create_proxy_pool(proxy_config)

        def _worker(worker_id: int) -> tuple[dict[str, list[dict]], list[dict], dict]:
            pw = sync_playwright().start()
            worker_browser = None
            ctx = None
            col = None
            timings: list[dict] = []
            processed_count = 0
            empty_quality = {"total": 0, "success": 0, "timeout": 0, "degraded": 0, "other": 0, "ips": 0, "lifespan": []}
            try:
                if not shared_proxy_pool:
                    return {}, [], empty_quality
                worker_browser = pw.chromium.launch(headless=headless, slow_mo=0, args=random_launch_args())
                ctx = worker_browser.new_context(viewport={"width": 1400, "height": 900})
                col = GoofishCollector(
                    context=ctx,
                    config=collector_config,
                    browser=worker_browser,
                    proxy_pool=shared_proxy_pool,
                    page_timeout_ms=page_timeout_ms,
                )
                col._proxy_retry_per_item = proxy_retry_per_item
                output: dict[str, list[dict]] = {}
                while True:
                    batch = _next_batch()
                    if not batch:
                        break
                    by_shop: dict[str, dict[str, Any]] = {}
                    for shop_key, shop_url, shop_name, item_url in batch:
                        by_shop.setdefault(shop_key, {"urls": [], "shopUrl": shop_url, "shopName": shop_name})["urls"].append(item_url)
                    for shop_key, info in by_shop.items():
                        start = time.perf_counter()
                        logger.thread_info(worker_id, f"{info['shopName']} ({len(info['urls'])} urls)")
                        items = col.collect_items(info["urls"], shop_referer=info["shopUrl"], log_prefix=f"  [worker {worker_id}] ")
                        processed_count += len(info["urls"])
                        output.setdefault(shop_key, []).extend(items)
                        elapsed = time.perf_counter() - start
                        timings.append({
                            "name": info["shopName"],
                            "elapsed_sec": elapsed,
                            "elapsed_text": GoofishCollector._format_duration(elapsed),
                            "item_count": len(items),
                            "avg_per_item": GoofishCollector._format_avg_per_item(elapsed, len(items)),
                            "failed_count": sum(1 for item in items if item.get("detailStatus") != "success"),
                        })
                    logger.progress_info(processed_count, total_items, f"worker {worker_id} processed {processed_count}/{total_items}")
                col._record_proxy_lifespan()
                quality = {
                    "total": col._proxy_total_attempts,
                    "success": col._proxy_success_count,
                    "timeout": col._proxy_timeout_count,
                    "degraded": col._proxy_degraded_count,
                    "other": col._proxy_other_error_count,
                    "ips": len(col._proxy_lifespan_history),
                    "lifespan": col._proxy_lifespan_history,
                }
                return output, timings, quality
            finally:
                if col:
                    col._close_item_context()
                if ctx is not None:
                    ctx.close()
                if worker_browser is not None:
                    worker_browser.close()
                pw.stop()

        all_timings: list[dict] = []
        all_qualities: list[dict] = []
        shop_results: dict[str, list[dict]] = {}
        with ThreadPoolExecutor(max_workers=workers) as executor:
            completed = 0
            for future in as_completed([executor.submit(_worker, worker_id) for worker_id in range(workers)]):
                completed += 1
                logger.progress_info(completed, workers, f"worker complete {completed}/{workers}")
                if progress_cb:
                    progress_cb(int(30 + 65 * completed / max(workers, 1)), f"phase2 workers {completed}/{workers}")
                items_map, timings, quality = future.result()
                for shop_key, items in items_map.items():
                    shop_results.setdefault(shop_key, []).extend(items)
                all_timings.extend(timings)
                all_qualities.append(quality)

        captured_at = beijing_now_iso()
        total_collected = 0
        for shop_key, items in shop_results.items():
            total_collected += len(items)
            meta = shop_meta.get(shop_key, {})
            shop_data = _build_shop_snapshot_data(
                shop_key,
                meta.get("shopUrl", ""),
                meta.get("shopName", ""),
                captured_at,
                items,
                collector_config,
                "completed" if items else "empty",
                task_id=task_id,
                on_sale_count=meta.get("onSaleCount", 0),
            )
            _save_shop_data(storage, shop_data)
        _print_phase2_summary(phase2_start, total_shops, total_collected, all_timings, all_qualities)
        return

    # Serial fallback（单店铺或无 proxy 时走串行）
    shop_timings: list[dict] = []
    for index, shop in enumerate(shops):
        item_urls = [item["itemUrl"] for item in shop.get("items", [])]
        if not item_urls:
            continue
        logger.info(f"[{index}/{total_shops}] collecting {shop.get('shopName', '')}: {len(item_urls)} items")
        start = time.perf_counter()
        captured_at = beijing_now_iso()
        try:
            items = collector.collect_items(item_urls, shop_referer=shop.get("shopUrl", ""), log_prefix=f"  [{index}/{total_shops}] ")
            shop_data = _build_shop_snapshot_data(
                shop["shopKey"],
                shop.get("shopUrl", ""),
                shop.get("shopName", ""),
                captured_at,
                items,
                collector_config,
                "completed" if items else "empty",
                task_id=task_id,
                on_sale_count=shop.get("onSaleCount", 0),
            )
            _save_shop_data(storage, shop_data)
            success_count = sum(1 for item in items if item.get("detailStatus") == "success")
            failed_count = len(items) - success_count
            elapsed = time.perf_counter() - start
            shop_timings.append({
                "name": shop.get("shopName", ""),
                "elapsed_sec": elapsed,
                "elapsed_text": GoofishCollector._format_duration(elapsed),
                "item_count": len(items),
                "avg_per_item": GoofishCollector._format_avg_per_item(elapsed, len(items)),
                "failed_count": failed_count,
            })
            logger.info(f"  complete: success={success_count}/{len(items)}, elapsed={GoofishCollector._format_duration(elapsed)}")
            if proxy_pool:
                report = collector.get_proxy_quality_report()
                if report:
                    logger.info(report)
        except Exception as exc:
            logger.error(f"  shop collection failed: {exc}")
            if not runtime_config.get("continue_when_failed", True):
                raise
        if progress_cb:
            progress_cb(int(30 + 65 * index / max(total_shops, 1)), f"phase2 shops {index}/{total_shops}")
    _print_phase2_serial_summary(phase2_start, total_shops, shop_timings)


def run_full(
    collector: GoofishCollector,
    storage,
    shop_urls: list[str],
    browser_config: dict,
    runtime_config: dict,
    proxy_pool,
    browser=None,
    collector_config: dict | None = None,
    page_timeout_ms: int = 10000,
    proxy_retry_per_item: int = 3,
    proxy_config: dict | None = None,
    task_id: str | None = None,
    progress_cb=None,
) -> None:
    proxy_config = proxy_config or {}
    p1 = int(proxy_config.get("phase1_workers", 1))
    p2 = int(proxy_config.get("phase2_workers", 3))
    urls = ItemUrlStorage(json_path=Path("cache") / f"item_urls_{task_id}.json") if task_id else ItemUrlStorage()

    try:
        if progress_cb:
            progress_cb(5, "phase1: extracting shop item links")
        phase1_entries = run_phase1(
            collector,
            shop_urls,
            urls,
            workers=p1,
            browser_config=browser_config,
            proxy_pool=proxy_pool,
            progress_cb=progress_cb,
        )
        total_urls = sum(len(entry.get("items", [])) for entry in phase1_entries)
        if total_urls == 0:
            # 输出诊断信息：打印每个店铺的采集状态，帮助排查问题
            for entry in phase1_entries:
                logger.warning(
                    f"Phase1 zero items: shop={entry.get('shopName', '')} "
                    f"status={entry.get('scanStatus')} "
                    f"msg={entry.get('statusMessage')} "
                    f"url={entry.get('shopUrl', '')}"
                )
            _save_phase1_empty_snapshots(storage, phase1_entries, collector_config or collector.config, task_id=task_id)
            statuses = sorted({entry.get("scanStatus") or "empty" for entry in phase1_entries})
            status_text = ", ".join(statuses) if statuses else "empty"
            raise RuntimeError(f"phase1 extracted no item links; scanStatus={status_text}")

        if progress_cb:
            progress_cb(30, "phase2: collecting item details")
        run_phase2(
            collector,
            storage,
            urls,
            runtime_config,
            proxy_pool,
            workers=p2,
            browser=browser,
            collector_config=collector_config or collector.config,
            page_timeout_ms=page_timeout_ms,
            proxy_retry_per_item=proxy_retry_per_item,
            proxy_config=proxy_config,
            browser_config=browser_config,
            task_id=task_id,
            progress_cb=progress_cb,
        )
        if progress_cb:
            progress_cb(95, "collection complete")
    finally:
        if task_id:
            try:
                urls.json_path.unlink(missing_ok=True)
            except Exception as exc:
                logger.warning(f"failed to remove temp item url cache: {exc}")


def _save_phase1_empty_snapshots(storage, phase1_entries: list[dict], collector_config: dict, task_id: str | None = None) -> None:
    """Persist phase-1 terminal shop states so failed inline runs are visible in analytics."""
    if not phase1_entries:
        return
    fallback_captured_at = beijing_now_iso()
    for entry in phase1_entries:
        captured_at = entry.get("capturedAt") or fallback_captured_at
        shop_key_for_id = entry.get("shopKey", "")
        uid = extract_user_id(shop_key_for_id) or shop_key_for_id.split("=")[-1] if "=" in shop_key_for_id else shop_key_for_id[-20:]
        snapshot = {
            "capturedAt": captured_at,
            "detailInterval": entry.get("detailInterval", float(collector_config.get("detail_interval_ms", 1500)) / 1000),
            "items": [],
            "scanLimit": entry.get("scanLimit", str(collector_config.get("scan_limit", 0))),
            "scanStatus": entry.get("scanStatus") or "empty",
            "statusMessage": entry.get("statusMessage") or "phase1 extracted no item links",
            "snapshotId": f"{captured_at}_{uid}",
            "onSaleCount": entry.get("onSaleCount", 0),
        }
        if task_id:
            snapshot["taskId"] = task_id
        shop_data = {
            "shopKey": entry["shopKey"],
            "shopIdentity": entry.get("shopIdentity") or entry.get("shopKey", ""),
            "shopUrl": entry.get("shopUrl", ""),
            "shopName": entry.get("shopName", ""),
            "createdAt": captured_at,
            "updatedAt": captured_at,
            "lastBackupAt": "",
            "lastBackupReminderAt": "",
            "snapshots": [snapshot],
        }
        _save_shop_data(storage, shop_data)


def _print_phase2_summary(start: float, total_shops: int, total_collected: int, all_timings: list[dict], all_qualities: list[dict]) -> None:
    elapsed = time.perf_counter() - start
    total_items = total_collected or sum(t.get("item_count", 0) for t in all_timings)
    failed = sum(t.get("failed_count", 0) for t in all_timings)
    logger.info("-" * 50)
    logger.info(
        f"  总用时: {GoofishCollector._format_duration(elapsed)} | "
        f"共 {total_shops} 个店铺 | 共 {total_items} 个商品 | "
        f"平均每商品 {GoofishCollector._format_avg_per_item(elapsed, total_items)}"
    )

    # IP 质量报告
    qt = {"total": 0, "success": 0, "timeout": 0, "degraded": 0, "other": 0, "lifespan": []}
    for q in all_qualities:
        for k in qt:
            if k == "lifespan":
                qt[k].extend(q.get(k, []))
            else:
                qt[k] += q.get(k, 0)
    if qt["total"] > 0:
        bad = qt["timeout"] + qt["degraded"] + qt["other"]
        bad_rate = bad / qt["total"] * 100
        if bad_rate <= 10:
            grade = "🟢 优秀"
        elif bad_rate <= 25:
            grade = "🟡 一般"
        elif bad_rate <= 40:
            grade = "🟠 偏差"
        else:
            grade = "🔴 很差"
        lifespan = qt["lifespan"]
        total_ips = len(lifespan)
        avg_life = f"{sum(lifespan) / total_ips:.1f}" if lifespan else "N/A"
        logger.info(f"  📊 IP 质量报告: {grade}")
        logger.info(f"  总尝试 {qt['total']} 次 | 成功 {qt['success']} | 拉黑 {bad}"
                    f"（超时 {qt['timeout']} · 反爬 {qt['degraded']} · 其他 {qt['other']}）")
        logger.info(f"  拉黑率 {bad_rate:.1f}%（超时率 {qt['timeout']/qt['total']*100:.1f}%"
                    f" · 反爬率 {qt['degraded']/qt['total']*100:.1f}%）")
        logger.info(f"  消耗 IP {total_ips} 个 | 平均每个存活 {avg_life} 条商品")

    # 店铺耗时
    if all_timings:
        logger.info("  店铺耗时:")
        for timing in all_timings:
            logger.info(
                f"    {timing.get('name', '')}: {timing.get('elapsed_text', '')} "
                f"items={timing.get('item_count', 0)} failed={timing.get('failed_count', 0)}"
            )


def _print_phase2_serial_summary(start: float, total_shops: int, shop_timings: list[dict]) -> None:
    elapsed = time.perf_counter() - start
    total_items = sum(t.get("item_count", 0) for t in shop_timings)
    failed = sum(t.get("failed_count", 0) for t in shop_timings)
    logger.info("-" * 50)
    logger.info(
        f"  总用时: {GoofishCollector._format_duration(elapsed)} | "
        f"共 {total_shops} 个店铺 | 共 {total_items} 个商品 | "
        f"平均每商品 {GoofishCollector._format_avg_per_item(elapsed, total_items)}"
    )
    if shop_timings:
        logger.info("  店铺耗时:")
        for timing in shop_timings:
            logger.info(
                f"    {timing.get('name', '')}: {timing.get('elapsed_text', '')} "
                f"items={timing.get('item_count', 0)} failed={timing.get('failed_count', 0)}"
            )


def run_items_only(
    collector: GoofishCollector,
    item_urls: list[str],
    storage: ManualItemStorage,
    progress_cb=None,
    log_prefix: str = "  ",
) -> dict:
    """Collect explicit item URLs and write them to manual item tables."""
    if not item_urls:
        return {"total": 0, "success": 0, "failed": 0}

    total = len(item_urls)
    items = collector.collect_items(item_urls, log_prefix=log_prefix)
    success = 0
    failed = 0
    captured_at = beijing_now_iso()

    for index, (url, item_result) in enumerate(zip(item_urls, items), start=1):
        if not item_result or item_result.get("detailStatus") != "success":
            failed += 1
        else:
            item_id = item_result.get("itemId") or extract_item_id(url) or url
            try:
                storage.save_item_result(
                    item_id=item_id,
                    item_url=url,
                    title=item_result.get("title"),
                    want_count=int(item_result.get("wantCount", 0) or 0),
                    view_count=int(item_result.get("viewCount", 0) or 0),
                    captured_at=captured_at,
                )
                success += 1
            except Exception as exc:
                logger.error(f"  manual item DB write failed itemId={item_id}: {exc}")
                failed += 1
        if progress_cb is not None:
            try:
                progress_cb(index, total, item_result.get("itemId") if item_result else None)
            except Exception:
                pass

    return {"total": total, "success": success, "failed": failed}


def run_batch_items_parallel(
    item_urls: list[str],
    progress_cb=None,
) -> dict:
    """批量采集商品 URL — 采集模块内部启动 1 个浏览器 + 多 context 并行。

    所有配置（并行路数、代理、浏览器参数）从 config.yaml 自行读取，
    worker 只需传入 URL 列表。
    """
    if not item_urls:
        return {"total": 0, "success": 0, "failed": 0}

    import time as _time
    import os as _os
    from config import ConfigManager

    _start_time = _time.time()

    _cfg_path = _os.environ.get(
        "GOOFISH_CONFIG_PATH",
        str(Path(__file__).resolve().parent / "config" / "config.yaml"),
    )
    cfg = ConfigManager.load(_cfg_path)

    proxy_config = cfg.proxy
    collector_config = cfg.collector
    browser_config = cfg.browser
    workers = int(proxy_config.get("phase2_workers", 3))
    headless = bool(browser_config.get("headless", False))
    batch_size = int(proxy_config.get("phase2_batch_size", 4))
    page_timeout_ms = int(browser_config.get("timeout_ms", 10000))
    proxy_retry_per_item = int(proxy_config.get("proxy_retry_per_item", 3))

    batches = [item_urls[i:i + batch_size] for i in range(0, len(item_urls), batch_size)]
    total = len(item_urls)
    success = 0
    failed = 0

    logger.info(f"启动 {min(len(batches), workers)} 路并行，{total} 件商品分 {len(batches)} 批")

    _quality_totals = {"total": 0, "success": 0, "timeout": 0, "degraded": 0, "other": 0, "lifespan": []}
    _THREAD_COLORS = ["\033[36m", "\033[32m", "\033[33m", "\033[34m", "\033[35m", "\033[91m"]

    # 轮询分配批次，确保每个工人有固定的 wid
    _num_workers = min(workers, len(batches))
    _worker_batches: list[list] = [[] for _ in range(_num_workers)]
    for i, b in enumerate(batches):
        _worker_batches[i % _num_workers].append(b)

    _shared_pool = create_proxy_pool(proxy_config)

    def _worker(wid: int) -> tuple:
            _pw = None
            _bi_browser = None
            _ctx = None
            _col = None
            _local_success = 0
            _local_failed = 0
            _log_prefix = f"  {_THREAD_COLORS[wid % len(_THREAD_COLORS)]}[线程{wid}]\033[0m "
            try:
                _pw = sync_playwright().start()
                _bi_browser = _pw.chromium.launch(
                    headless=headless, slow_mo=0,
                    args=[
                        "--disable-blink-features=AutomationControlled",
                        "--disk-cache-size=0",
                        "--disable-application-cache",
                    ],
                )
                _ctx = _bi_browser.new_context(viewport={"width": 1400, "height": 900})
                _ctx.set_default_timeout(page_timeout_ms)
                _col = GoofishCollector(
                    context=_ctx, config=collector_config,
                    browser=_bi_browser if _shared_pool else None, proxy_pool=_shared_pool,
                    page_timeout_ms=page_timeout_ms,
                )
                if _shared_pool:
                    _col._proxy_retry_per_item = proxy_retry_per_item

                _storage = ManualItemStorage()
                for _batch in _worker_batches[wid]:
                    _result = run_items_only(_col, _batch, _storage, log_prefix=_log_prefix)
                    _local_success += _result.get("success", 0)
                    _local_failed += _result.get("failed", 0)

                _quality = {
                    "total": _col._proxy_total_attempts,
                    "success": _col._proxy_success_count,
                    "timeout": _col._proxy_timeout_count,
                    "degraded": _col._proxy_degraded_count,
                    "other": _col._proxy_other_error_count,
                    "lifespan": _col._proxy_lifespan_history.copy(),
                }
                return (_local_success, _local_failed, _quality)
            finally:
                if _col:
                    _col._close_item_context()
                if _ctx:
                    _ctx.close()
                if _bi_browser:
                    _bi_browser.close()
                if _pw:
                    _pw.stop()
    with ThreadPoolExecutor(max_workers=_num_workers) as executor:
        futures = [executor.submit(_worker, i) for i in range(_num_workers)]
        for future in as_completed(futures):
            try:
                s, f, q = future.result()
                success += s
                failed += f
                for k in ("total", "success", "timeout", "degraded", "other"):
                    _quality_totals[k] += q.get(k, 0)
                _quality_totals["lifespan"].extend(q.get("lifespan", []))
            except Exception as exc:
                logger.error(f"  batch parallel worker failed: {exc}")
            if progress_cb is not None:
                try:
                    progress_cb(success + failed, total, None)
                except TypeError:
                    pass
                except Exception:
                    pass

    # 输出汇总 IP 质量报告
    qt = _quality_totals
    if qt["total"] > 0:
        bad = qt["timeout"] + qt["degraded"] + qt["other"]
        bad_rate = bad / qt["total"] * 100
        if bad_rate <= 10:
            grade = "🟢 优秀"
        elif bad_rate <= 25:
            grade = "🟡 一般"
        elif bad_rate <= 40:
            grade = "🟠 偏差"
        else:
            grade = "🔴 很差"
        lifespan = qt["lifespan"]
        total_ips = len(lifespan)
        avg_life = f"{sum(lifespan) / total_ips:.1f}" if lifespan else "N/A"
        logger.info("-" * 50)
        logger.info(f"采集完成: 成功 {success}/{total}，失败 {failed}")
        logger.info(f"  📊 IP 质量报告: {grade}")
        logger.info(f"  总尝试 {qt['total']} 次 | 成功 {qt['success']} | 拉黑 {bad}"
                    f"（超时 {qt['timeout']} · 反爬 {qt['degraded']} · 其他 {qt['other']}）")
        logger.info(f"  拉黑率 {bad_rate:.1f}%（超时率 {qt['timeout']/qt['total']*100:.1f}%"
                    f" · 反爬率 {qt['degraded']/qt['total']*100:.1f}%）")
        logger.info(f"  消耗 IP {total_ips} 个 | 平均每个存活 {avg_life} 条商品")
        _elapsed = _time.time() - _start_time
        _avg = _elapsed / total if total > 0 else 0
        logger.info(f"  总用时: {_elapsed:.1f}秒 | 共 {total} 个商品 | 平均每商品 {_avg:.1f}秒")
    else:
        logger.info("-" * 50)
        logger.info(f"采集完成: 成功 {success}/{total}，失败 {failed}")

    return {"total": total, "success": success, "failed": failed}
