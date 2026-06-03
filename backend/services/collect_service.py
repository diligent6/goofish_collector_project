"""采集服务层 — 创建和管理采集任务。"""

from __future__ import annotations

from datetime import datetime
from typing import Optional
from urllib.parse import urlparse, parse_qs

from sqlalchemy.orm import Session

from backend.dao.collect_task_dao import CollectTaskDAO
from backend.dao.shop_link_dao import ShopLinkDAO
from backend.dao.item_link_dao import ItemLinkDAO
from backend.models.collect_task import CollectTask
from backend.models.link import ShopLink, ItemLink


def _gen_id(prefix: str) -> str:
    import random
    return f"{prefix}_{random.randint(1000000000, 9999999999)}"


def _now() -> str:
    return datetime.now().isoformat()


def _clean_shop_url(raw_url: str) -> str:
    """净化店铺链接，只保留 userId 参数。"""
    try:
        parsed = urlparse(raw_url)
        params = parse_qs(parsed.query)
        user_id = params.get("userId", [None])[0]
        if user_id:
            return f"https://www.goofish.com/personal?userId={user_id}"
    except Exception:
        pass
    return raw_url.strip()


def enqueue_task(session: Session, kind: str, target_id: str, payload: Optional[str] = None) -> CollectTask:
    task = CollectTask(
        task_id=_gen_id("ct_"),
        target_kind=kind,
        target_id=target_id,
        payload=payload,
        status="queued",
        progress=0,
        message="",
        created_at=_now(),
        updated_at=_now(),
    )
    CollectTaskDAO.create(session, task)

    if kind == "shop":
        ShopLinkDAO.update_status(session, target_id, "queued", last_run_at=_now())
    elif kind == "item":
        ItemLinkDAO.update_status(session, target_id, "queued")

    session.commit()
    session.refresh(task)
    return task


def batch_collect_items(session: Session, urls: list[str]) -> dict:
    """批量采集商品：所有 URL 合为一个 batch_items 任务，由 worker 内部多线程并行。"""
    import json
    valid_urls: list[str] = []
    seen: set[str] = set()
    skipped = 0
    failed = 0

    for url in urls:
        url = url.strip()
        if not url:
            failed += 1
            continue
        if url in seen:
            skipped += 1
            continue
        seen.add(url)

        try:
            existing = ItemLinkDAO.find_by_url(session, url)
            if not existing:
                link = ItemLink(
                    id=_gen_id("i_"), url=url, note=None,
                    last_status="idle", created_at=_now(),
                )
                existing = ItemLinkDAO.create(session, link)

            if existing.last_status in ("running", "queued"):
                skipped += 1
                continue

            valid_urls.append(url)
        except Exception:
            failed += 1

    if not valid_urls:
        return {
            "success": True,
            "message": f"没有可采集的商品（{skipped} 个已在队列中，{failed} 个失败）",
            "collected": 0,
            "failed": skipped + failed,
            "task_ids": [],
        }

    task = enqueue_task(session, "batch_items", "", payload=json.dumps(valid_urls))
    for url in valid_urls:
        link = ItemLinkDAO.find_by_url(session, url)
        if link:
            ItemLinkDAO.update_status(session, link.id, "queued")
    session.commit()

    return {
        "success": True,
        "message": f"批量采集已启动，{len(valid_urls)} 件商品",
        "collected": len(valid_urls),
        "failed": skipped + failed,
        "task_ids": [task.task_id],
    }


def batch_collect_shops(session: Session, urls: list[str]) -> dict:
    queued_ids: list[str] = []
    seen_ids: set[str] = set()
    skipped = 0
    failed = 0

    for url in urls:
        url = url.strip()
        if not url:
            failed += 1
            continue

        try:
            clean_url = _clean_shop_url(url)
            existing = ShopLinkDAO.get_by_url(session, clean_url)
            if not existing:
                link = ShopLink(
                    id=_gen_id("s_"),
                    url=clean_url,
                    shop_key=clean_url,
                    note=None,
                    last_status="idle",
                    created_at=_now(),
                )
                existing = ShopLinkDAO.create(session, link)

            if existing.id in seen_ids:
                skipped += 1
                continue
            seen_ids.add(existing.id)

            if existing.last_status in ("running", "queued"):
                skipped += 1
                continue

            queued_ids.append(existing.id)
        except Exception:
            failed += 1

    if not queued_ids:
        return {
            "success": True,
            "message": f"没有可采集的店铺（{skipped} 个已在队列中，{failed} 个失败）",
            "collected": 0,
            "failed": skipped + failed,
            "task_ids": [],
        }

    import json
    task = enqueue_task(session, "batch_shops", "", payload=json.dumps(queued_ids))
    for shop_id in queued_ids:
        ShopLinkDAO.update_status(session, shop_id, "queued", last_run_at=_now())
    session.commit()

    return {
        "success": True,
        "message": f"批量采集已启动: {len(queued_ids)} 个店铺",
        "collected": len(queued_ids),
        "failed": skipped + failed,
        "task_ids": [task.task_id],
    }


def list_tasks(session: Session) -> list:
    return [t for t in CollectTaskDAO.get_all(session)]


def get_task(session: Session, task_id: str):
    task = CollectTaskDAO.get_by_id(session, task_id)
    return task
