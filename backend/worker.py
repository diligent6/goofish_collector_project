"""采集任务 worker 进程。

独立运行：python worker.py
轮询 collect_tasks 表（status=queued），分别执行店铺采集（pipeline.run_full）和
商品采集（pipeline.run_items_only），进度回写 collect_tasks 与对应的 *_links 表。
"""

from __future__ import annotations

import os
import sys
import time
import json
import traceback
from datetime import datetime
from pathlib import Path

_BACKEND_DIR = Path(__file__).resolve().parent
_PROJECT_ROOT = _BACKEND_DIR.parent
_COLLECTOR_DIR = _PROJECT_ROOT / "goofish_collector"

# Windows GBK 控制台无法编码 emoji，全局劫持 print 用 errors=replace
import builtins as _builtins
_original_print = _builtins.print
def _safe_print(*args, **kwargs):
    _original_print(*(str(a).encode('utf-8', errors='replace').decode('utf-8', errors='replace') for a in args), **kwargs)
_builtins.print = _safe_print

import sys as _sys
import os as _os
_os.environ.setdefault('PYTHONIOENCODING', 'utf-8')
try:
    _sys.stdout.reconfigure(encoding='utf-8', errors='replace')
except Exception:
    try:
        import io
        _sys.stdout = io.TextIOWrapper(_sys.stdout.buffer, encoding='utf-8', errors='replace')
    except Exception:
        pass

sys.path.insert(0, str(_BACKEND_DIR))
sys.path.insert(0, str(_PROJECT_ROOT))

from backend.database import SessionLocal, startup_init
from backend.dao.collect_task_dao import CollectTaskDAO
from backend.dao.shop_link_dao import ShopLinkDAO
from backend.dao.item_link_dao import ItemLinkDAO
from backend.dao.shop_dao import ShopDAO
from backend.dao.manual_item_dao import ManualItemDAO


def _get_shop_keys_from_target(session, kind: str, target_id: str | None, payload: str | None) -> list[str]:
    shop_keys: list[str] = []

    def _get_shop_key(link) -> str | None:
        if link.shop_key:
            return link.shop_key
        # 兜底：从 URL 提取 userId 构造 shop_key（兼容 shop_key=NULL 的旧链接）
        try:
            from urllib.parse import urlparse, parse_qs
            parsed = urlparse(link.url)
            user_id = parse_qs(parsed.query).get("userId", [None])[0]
            if user_id:
                return f"https://www.goofish.com/personal?userId={user_id}"
        except Exception:
            pass
        return None

    if kind == "shop" and target_id:
        link = ShopLinkDAO.get_by_id(session, target_id)
        key = _get_shop_key(link) if link else None
        if key:
            shop_keys = [key]
    elif kind == "batch_shops" and payload:
        try:
            shop_ids = json.loads(payload) if isinstance(payload, str) else payload
            if shop_ids and isinstance(shop_ids, list):
                for shop_id in shop_ids:
                    link = ShopLinkDAO.get_by_id(session, shop_id)
                    key = _get_shop_key(link) if link else None
                    if key:
                        shop_keys.append(key)
        except Exception:
            pass
    return shop_keys


def _ensure_collector_on_path() -> None:
    """延迟把 collector 目录注入 sys.path，避免污染 backend 的 main import。"""
    p = str(_COLLECTOR_DIR)
    if p not in sys.path:
        sys.path.append(p)

POLL_INTERVAL_SEC = float(os.environ.get("WORKER_POLL_SEC", "2"))
CONFIG_PATH = os.environ.get(
    "GOOFISH_CONFIG_PATH",
    str(_COLLECTOR_DIR / "config" / "config.yaml"),
)
BACKEND_URL = os.environ.get("BACKEND_URL", "http://localhost:8765")


def _now() -> str:
    return datetime.now().isoformat()


def _invalidate_analysis_cache() -> None:
    """通知 backend 清掉 analysis 内存缓存（worker 是独立进程，必须走 HTTP）。"""
    import urllib.request
    try:
        req = urllib.request.Request(
            f"{BACKEND_URL}/api/analysis/invalidate",
            method="POST",
        )
        urllib.request.urlopen(req, timeout=3).read()
    except Exception as e:
        print(f"[worker] invalidate cache failed (非致命): {e}")


def _reset_stuck_running_tasks() -> None:
    """worker 启动时，把残留的 status=running 任务标 failed，避免永远卡住。"""
    session = SessionLocal()
    try:
        from backend.models.collect_task import CollectTask
        stuck = session.query(CollectTask).filter(CollectTask.status == "running").all()
        if not stuck:
            return
        msg = "worker 重启，任务被中断"
        for t in stuck:
            t.status = "failed"
            t.message = msg
            t.updated_at = _now()
            if t.target_kind == "shop":
                ShopLinkDAO.update_status(session, t.target_id, "failed", last_run_at=_now())
            else:
                ItemLinkDAO.update_status(session, t.target_id, "failed")
        session.commit()
        print(f"[worker] reset {len(stuck)} stuck running task(s) → failed")
    finally:
        session.close()


def _set_link_status(kind: str, link_id: str, status: str) -> None:
    session = SessionLocal()
    try:
        if kind == "shop":
            ShopLinkDAO.update_status(session, link_id, status, last_run_at=_now())
        else:
            ItemLinkDAO.update_status(session, link_id, status)
    finally:
        session.close()


def _set_task(task_id: str, status: str | None = None, progress: int | None = None, message: str | None = None) -> None:
    session = SessionLocal()
    try:
        if status is not None:
            CollectTaskDAO.update_status(session, task_id, status, message=message, progress=progress)
        else:
            CollectTaskDAO.update_progress(session, task_id, progress or 0, message=message)
    finally:
        session.close()


def _claim_next() -> dict | None:
    session = SessionLocal()
    try:
        task = CollectTaskDAO.claim_next_queued(session)
        if not task:
            return None
        return {
            "task_id": task.task_id,
            "target_kind": task.target_kind,
            "target_id": task.target_id,
            "payload": task.payload,
        }
    finally:
        session.close()


def _build_collector_and_browser():
    """组装一个 GoofishCollector + browser/context（与 main.py 相同）。

    A4: headless 直接读 config.yaml 的 browser.headless，不用环境变量
    A6: 中途任意一步抛异常都要把已 start 的 pw 关掉，避免进程泄漏
    """
    _ensure_collector_on_path()
    from playwright.sync_api import sync_playwright
    from collector.engine import GoofishCollector
    from config import ConfigManager
    from pipeline import create_proxy_pool
    from proxy.fingerprint import random_launch_args

    cfg = ConfigManager.load(CONFIG_PATH)
    pw = sync_playwright().start()
    try:
        browser = pw.chromium.launch(
            headless=bool(cfg.browser.get("headless", False)),
            slow_mo=int(cfg.browser.get("slow_mo_ms", 0)),
            args=random_launch_args(),
        )
        ctx = browser.new_context(viewport={"width": 1400, "height": 900})
        ctx.set_default_timeout(int(cfg.browser.get("timeout_ms", 30000)))

        proxy_pool = create_proxy_pool(cfg.proxy)
        collector = GoofishCollector(
            context=ctx,
            config=cfg.collector,
            browser=browser if proxy_pool else None,
            proxy_pool=proxy_pool,
            page_timeout_ms=int(cfg.browser.get("timeout_ms", 10000)),
        )
        if proxy_pool:
            collector._proxy_retry_per_item = int(cfg.proxy.get("proxy_retry_per_item", 3))
    except Exception:
        try:
            pw.stop()
        finally:
            raise

    def _close():
        try:
            if proxy_pool:
                collector._close_item_context()
            ctx.close()
            browser.close()
        finally:
            pw.stop()

    return cfg, collector, proxy_pool, _close


def _run_shop_task(task: dict) -> None:
    """对单条 shop_link 跑全量采集（阶段 1+2），写入 shops/snapshots/items/item_records。"""
    _ensure_collector_on_path()
    from pipeline import run_full
    from storage.db_storage import DbStorage
    from input import DbShopLinkReader

    targets = DbShopLinkReader(link_id=task["target_id"]).load_targets()
    if not targets:
        raise RuntimeError(f"shop_link 不存在: {task['target_id']}")
    shop_url = targets[0]["url"]

    cfg, collector, proxy_pool, close = _build_collector_and_browser()
    try:
        storage = DbStorage()

        def _progress(pct: int, msg: str):
            _set_task(task["task_id"], progress=pct, message=msg)

        _set_task(task["task_id"], progress=5, message="启动采集")
        run_full(
            collector,
            storage,
            [shop_url],
            cfg.browser,
            cfg.runtime,
            proxy_pool,
            browser=collector._browser if proxy_pool else None,
            collector_config=cfg.collector,
            page_timeout_ms=int(cfg.browser.get("timeout_ms", 10000)),
            proxy_retry_per_item=int(cfg.proxy.get("proxy_retry_per_item", 3)),
            proxy_config=cfg.proxy,
            task_id=task["task_id"],
            progress_cb=_progress,
        )
    finally:
        close()


def _run_item_task(task: dict) -> None:
    """对单条 item_link 跑商品 URL 采集，写入 manual_items/manual_item_records。"""
    _ensure_collector_on_path()
    from pipeline import run_items_only
    from storage.manual_item_storage import ManualItemStorage
    from input import DbItemLinkReader

    targets = DbItemLinkReader(link_id=task["target_id"]).load_item_targets()
    if not targets:
        raise RuntimeError(f"item_link 不存在: {task['target_id']}")
    item_url = targets[0]["url"]

    _, collector, _, close = _build_collector_and_browser()
    try:
        storage = ManualItemStorage()

        def _progress(done, total, _id):
            pct = int(done * 100 / max(total, 1))
            _set_task(task["task_id"], progress=pct, message=f"采集中 {done}/{total}")

        _set_task(task["task_id"], progress=10, message="启动采集")
        run_items_only(collector, [item_url], storage, progress_cb=_progress)
    finally:
        close()


def _run_batch_shops(task: dict) -> None:
    """批量店铺采集：从 payload 读取 shop_ids，并行跑 phase1+phase2。"""
    _ensure_collector_on_path()
    from pipeline import run_phase1, run_phase2
    from storage.db_storage import DbStorage
    from storage.item_url_storage import ItemUrlStorage
    from input import DbShopLinkReader

    payload = task.get("payload")
    if not payload:
        raise RuntimeError("batch_shops 任务缺少 payload")

    try:
        shop_ids = json.loads(payload) if isinstance(payload, str) else payload
    except Exception as e:
        raise RuntimeError(f"payload 解析失败: {e}")

    if not shop_ids or not isinstance(shop_ids, list):
        raise RuntimeError("payload 必须是店铺 ID 列表")

    session = SessionLocal()
    try:
        shop_urls = []
        for shop_id in shop_ids:
            link = ShopLinkDAO.get_by_id(session, shop_id)
            if link:
                shop_urls.append(link.url)
                ShopLinkDAO.update_status(session, shop_id, "running", last_run_at=_now())
        session.commit()
    finally:
        session.close()

    if not shop_urls:
        raise RuntimeError("没有找到有效的店铺链接")

    cfg, collector, proxy_pool, close = _build_collector_and_browser()
    try:
        db_storage = DbStorage()
        item_url_storage = ItemUrlStorage()

        def _progress(pct: int, msg: str):
            _set_task(task["task_id"], progress=pct, message=msg)

        _set_task(task["task_id"], progress=5, message=f"开始批量采集 {len(shop_urls)} 个店铺")

        _progress(10, "阶段1: 提取商品链接")
        run_phase1(
            collector,
            shop_urls,
            item_url_storage,
            workers=min(len(shop_urls), 3),
            browser_config=cfg.browser,
            proxy_pool=proxy_pool,
            progress_cb=_progress,
        )

        _progress(50, "阶段2: 采集商品详情")
        run_phase2(
            collector,
            db_storage,
            item_url_storage,
            cfg.runtime,
            proxy_pool,
            workers=int(cfg.proxy.get("phase2_workers", 3)),
            browser=collector._browser if proxy_pool else None,
            collector_config=cfg.collector,
            page_timeout_ms=int(cfg.browser.get("timeout_ms", 10000)),
            proxy_retry_per_item=int(cfg.proxy.get("proxy_retry_per_item", 3)),
            proxy_config=cfg.proxy,
            task_id=task["task_id"],
            progress_cb=_progress,
        )

        # 先标记本次采集，再删链接
        session = SessionLocal()
        try:
            shop_keys_for_batch = []
            for shop_id in shop_ids:
                link = ShopLinkDAO.get_by_id(session, shop_id)
                if link and link.shop_key:
                    shop_keys_for_batch.append(link.shop_key)
            if shop_keys_for_batch:
                ShopDAO.clear_all_current_batch(session)
                ShopDAO.mark_current_batch(session, shop_keys_for_batch)
        finally:
            session.close()

        session = SessionLocal()
        try:
            for shop_id in shop_ids:
                ShopLinkDAO.delete(session, shop_id)
        finally:
            session.close()

    finally:
        close()


def _run_batch_items(task: dict) -> None:
    """批量采集商品 URL：只传 URL 给采集模块，采集模块内部自己读配置 + 起浏览器 + 并行。"""
    _ensure_collector_on_path()
    from pipeline import run_batch_items_parallel

    payload = task.get("payload")
    if not payload:
        raise RuntimeError("batch_items 任务缺少 payload")
    try:
        item_urls = json.loads(payload) if isinstance(payload, str) else payload
    except Exception as e:
        raise RuntimeError(f"payload 解析失败: {e}")
    if not item_urls or not isinstance(item_urls, list):
        raise RuntimeError("payload 必须是 URL 列表")

    def _progress(done, total, _id):
        pct = int(10 + 80 * done / max(total, 1))
        _set_task(task["task_id"], progress=pct, message=f"采集中 {done}/{total}")

    _set_task(task["task_id"], progress=10,
              message=f"启动采集 {len(item_urls)} 件商品")
    run_batch_items_parallel(item_urls=item_urls, progress_cb=_progress)


def _update_batch_item_links(task: dict, status: str) -> None:
    """批量更新 batch_items 任务中所有商品链接的 last_status。"""
    payload = task.get("payload")
    if not payload:
        return
    try:
        urls = json.loads(payload) if isinstance(payload, str) else payload
    except Exception:
        return
    if not urls or not isinstance(urls, list):
        return
    session = SessionLocal()
    try:
        for url in urls:
            link = ItemLinkDAO.find_by_url(session, url)
            if link:
                ItemLinkDAO.update_status(session, link.id, status)
        session.commit()
    finally:
        session.close()


def _mark_item_batch(task: dict) -> None:
    """从 batch_items 任务的 payload 提取 item_id，标记为本次采集批次。"""
    payload = task.get("payload")
    if not payload:
        return
    try:
        urls = json.loads(payload) if isinstance(payload, str) else payload
    except Exception:
        return
    if not urls or not isinstance(urls, list):
        return

    # 从 URL 列表提取 item_id
    from urllib.parse import urlparse, parse_qs
    item_ids: list[str] = []
    for url in urls:
        try:
            parsed = urlparse(url)
            params = parse_qs(parsed.query)
            item_id = (params.get("id") or params.get("itemId") or [None])[0]
            if item_id:
                item_ids.append(item_id)
        except Exception:
            continue

    if not item_ids:
        return

    session = SessionLocal()
    try:
        ManualItemDAO.clear_all_current_batch(session)
        ManualItemDAO.mark_current_batch(session, item_ids)
    finally:
        session.close()


def _run_one(task: dict) -> None:
    kind = task["target_kind"]
    target_id = task.get("target_id")
    print(f"[worker] picked {task['task_id']} kind={kind} target={target_id}")

    if kind == "batch_items":
        _update_batch_item_links(task, "running")
    elif kind != "batch_shops" and target_id:
        _set_link_status(kind, target_id, "running")

    _set_task(task["task_id"], progress=0, message="开始采集")
    try:
        if kind == "shop":
            _run_shop_task(task)
        elif kind == "batch_shops":
            _run_batch_shops(task)
        elif kind == "batch_items":
            _run_batch_items(task)
        else:
            _run_item_task(task)
    except Exception as e:
        traceback.print_exc()
        _set_task(task["task_id"], status="failed", message=f"{type(e).__name__}: {e}")
        if kind != "batch_shops" and target_id:
            _set_link_status(kind, target_id, "failed")
        elif kind == "batch_shops":
            payload = task.get("payload")
            if payload:
                try:
                    shop_ids = json.loads(payload) if isinstance(payload, str) else payload
                    session = SessionLocal()
                    try:
                        for shop_id in shop_ids:
                            ShopLinkDAO.update_status(session, shop_id, "failed", last_run_at=_now())
                        session.commit()
                    finally:
                        session.close()
                except Exception:
                    pass
        elif kind == "batch_items":
            _update_batch_item_links(task, "failed")
        _invalidate_analysis_cache()
        return

    _set_task(task["task_id"], status="success", progress=100, message="采集完成")

    # 先标记本次采集（shop_links 还没删，能查到店铺信息）
    # batch_shops 已在 _run_batch_shops 内部提前标记，这里不重复处理
    if kind == "shop":
        session = SessionLocal()
        try:
            shop_keys = _get_shop_keys_from_target(session, kind, target_id, task.get("payload"))
            if shop_keys:
                ShopDAO.clear_all_current_batch(session)
                ShopDAO.mark_current_batch(session, shop_keys)
        finally:
            session.close()

    # 再删链接（标记完成后清理采集任务队列）
    if kind == "batch_items":
        _update_batch_item_links(task, "success")
        _mark_item_batch(task)
    elif kind == "shop" and target_id:
        session = SessionLocal()
        try:
            ShopLinkDAO.delete(session, target_id)
        finally:
            session.close()
    elif target_id:
        _set_link_status(kind, target_id, "success")
    
    _invalidate_analysis_cache()


def main() -> None:
    startup_init()
    _reset_stuck_running_tasks()
    print(f"[worker] started, polling every {POLL_INTERVAL_SEC}s, backend={BACKEND_URL}")
    while True:
        try:
            task = _claim_next()
        except Exception as e:
            print(f"[worker] claim error: {e}")
            time.sleep(POLL_INTERVAL_SEC)
            continue

        if not task:
            time.sleep(POLL_INTERVAL_SEC)
            continue

        try:
            _run_one(task)
        except Exception as e:
            print(f"[worker] _run_one crashed: {e}")
            traceback.print_exc()
            time.sleep(POLL_INTERVAL_SEC)


if __name__ == "__main__":
    main()
