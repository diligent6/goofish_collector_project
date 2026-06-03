"""采集相关 API 路由。"""

from __future__ import annotations

import random
from datetime import datetime
from urllib.parse import urlparse, parse_qs

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import text

from backend.database import get_session
from backend.dao.collect_task_dao import CollectTaskDAO
from backend.dao.item_link_dao import ItemLinkDAO
from backend.dao.shop_link_dao import ShopLinkDAO
from backend.dao.manual_item_dao import ManualItemDAO
from backend.models.snapshot import Snapshot
from backend.models.item import Item
from backend.models.shop import Shop
from backend.models.item_record import ItemRecord
from backend.models.collect_task import CollectTask
from backend.models.link import ItemLink
from backend.services import collect_service
from backend.schemas.collect import CollectTaskResponse

router = APIRouter(prefix="/api/collect", tags=["collect"])


def _gen_id(prefix: str) -> str:
    return f"{prefix}_{random.randint(1000000000, 9999999999)}"


def _now() -> str:
    return datetime.now().isoformat()


# ---------- Shop links CRUD ----------

@router.get("/shop-links")
def list_shop_links(session: Session = Depends(get_session)):
    links = ShopLinkDAO.get_all(session)
    return {"items": links}


@router.post("/shop-links")
def create_shop_link(data: dict, session: Session = Depends(get_session)):
    raw_url = data.get("url", "").strip()
    if not raw_url:
        raise HTTPException(status_code=400, detail="url 不能为空")
    clean_url = _clean_shop_url(raw_url)

    from backend.models.link import ShopLink
    link = ShopLink(
        id=_gen_id("s_"),
        url=clean_url,
        shop_key=clean_url,
        note=data.get("note"),
        last_status="idle",
        created_at=_now(),
    )
    ShopLinkDAO.create(session, link)
    return link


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
    return raw_url


@router.put("/shop-links/{link_id}")
def update_shop_link(link_id: str, data: dict, session: Session = Depends(get_session)):
    link = ShopLinkDAO.get_by_id(session, link_id)
    if not link:
        raise HTTPException(status_code=404, detail="链接不存在")
    if "url" in data:
        link.url = _clean_shop_url(data["url"])
        link.shop_key = link.url
    if "note" in data:
        link.note = data["note"]
    session.commit()
    session.refresh(link)
    return link


@router.delete("/shop-links/{link_id}")
def delete_shop_link(link_id: str, session: Session = Depends(get_session)):
    link = ShopLinkDAO.get_by_id(session, link_id)
    if not link:
        raise HTTPException(status_code=404, detail="链接不存在")
    session.delete(link)
    session.commit()
    return {"ok": True}


# ---------- Item links CRUD ----------

@router.get("/item-links")
def list_item_links(session: Session = Depends(get_session)):
    links = ItemLinkDAO.get_all(session)
    return {"items": links}


@router.post("/item-links")
def create_item_link(data: dict, session: Session = Depends(get_session)):
    url = data.get("url", "").strip()
    if not url:
        raise HTTPException(status_code=400, detail="url 不能为空")
    link = ItemLink(
        id=_gen_id("i_"),
        url=url,
        note=data.get("note"),
        last_status="idle",
        created_at=_now(),
    )
    ItemLinkDAO.create(session, link)
    return link


@router.put("/item-links/{link_id}")
def update_item_link(link_id: str, data: dict, session: Session = Depends(get_session)):
    link = ItemLinkDAO.get_by_id(session, link_id)
    if not link:
        raise HTTPException(status_code=404, detail="链接不存在")
    if "url" in data:
        link.url = data["url"]
    if "note" in data:
        link.note = data["note"]
    session.commit()
    session.refresh(link)
    return link


@router.delete("/item-links/{link_id}")
def delete_item_link(link_id: str, session: Session = Depends(get_session)):
    link = ItemLinkDAO.get_by_id(session, link_id)
    if not link:
        raise HTTPException(status_code=404, detail="链接不存在")
    session.delete(link)
    session.commit()
    return {"ok": True}


# ---------- Shop collect ----------

@router.post("/shops/{link_id}/run", response_model=CollectTaskResponse)
def run_shop(link_id: str, session: Session = Depends(get_session)):
    link = ShopLinkDAO.get_by_id(session, link_id)
    if not link:
        raise HTTPException(status_code=404, detail="链接不存在")
    return collect_service.enqueue_task(session, "shop", link_id)


@router.post("/shops/batch-run")
def batch_run_shops(data: dict, session: Session = Depends(get_session)):
    urls = data.get("urls", [])
    if not urls:
        raise HTTPException(status_code=400, detail="urls 不能为空")
    return collect_service.batch_collect_shops(session, urls)


# ---------- Item collect ----------

@router.post("/items/{link_id}/run")
def run_item(link_id: str, session: Session = Depends(get_session)):
    if not ItemLinkDAO.get_by_id(session, link_id):
        raise HTTPException(status_code=404, detail="链接不存在")
    return collect_service.enqueue_task(session, "item", link_id)


@router.post("/items/batch-run")
def batch_run_items(data: dict, session: Session = Depends(get_session)):
    urls = data.get("urls", [])
    if not urls:
        raise HTTPException(status_code=400, detail="urls 不能为空")
    return collect_service.batch_collect_items(session, urls)


# ---------- Item links (添加/管理) ----------

@router.post("/item-links/batch")
def batch_create_item_links(data: dict, session: Session = Depends(get_session)):
    """批量添加商品链接。

    同时写入 item_links（供采集器 worker 消费）和 manual_items（供商品分析页面展示）。
    新增的 manual_item 中 first_collected_at / last_collected_at 均为 NULL → 显示为"未采集"状态。
    可选参数 groupId: 将新增的商品都归属到指定分组。
    """
    urls = data.get("urls", [])
    group_id = data.get("groupId")
    if not urls:
        raise HTTPException(status_code=400, detail="urls 不能为空")

    inserted = 0
    skipped = 0

    for url in urls:
        url = url.strip()
        if not url:
            skipped += 1
            continue

        # 从 URL 中提取 item_id
        try:
            parsed = urlparse(url)
            params = parse_qs(parsed.query)
            item_id = (params.get("id") or params.get("itemId") or [None])[0]
            if not item_id:
                skipped += 1
                continue
        except Exception:
            skipped += 1
            continue

        # 检查 manual_items 是否已存在
        existing_item = ManualItemDAO.get_by_id(session, item_id)
        if existing_item:
            skipped += 1
            continue

        # 创建 item_link（供采集器使用），如已存在则跳过
        existing_link = ItemLinkDAO.find_by_url(session, url)
        if not existing_link:
            link = ItemLink(
                id=_gen_id("i_"),
                url=url,
                note=None,
                last_status="idle",
                created_at=_now(),
            )
            ItemLinkDAO.create(session, link)

        # 创建 manual_item —— first_collected_at=NULL → 商品分析页显示"未采集"
        ManualItemDAO.create(session, item_id, url, group_id=group_id)
        inserted += 1

    return {"inserted": inserted, "skipped": skipped}


# ---------- Tasks ----------

@router.get("/tasks")
def list_tasks(session: Session = Depends(get_session)):
    return collect_service.list_tasks(session)


@router.get("/tasks/history")
def get_task_history(
    page: int = 1,
    page_size: int = 20,
    session: Session = Depends(get_session),
):
    """获取采集历史（分页）：按 task_id 聚合，列出每次采集的店铺和商品数。"""
    # 获取总任务数
    total_row = session.execute(text("""
        SELECT COUNT(DISTINCT t.task_id)
        FROM collect_tasks t
        JOIN snapshots s ON s.task_id = t.task_id
        WHERE t.target_kind IN ('shop', 'batch_shops')
    """)).scalar()
    total = total_row or 0

    # 分页取 task_id 列表（最早创建的排前面，注意 created_at DESC 取最新 N 条）
    offset = (page - 1) * page_size
    task_rows = session.execute(text("""
        SELECT DISTINCT t.task_id, t.status, t.created_at
        FROM collect_tasks t
        JOIN snapshots s ON s.task_id = t.task_id
        WHERE t.target_kind IN ('shop', 'batch_shops')
        ORDER BY t.created_at DESC
        LIMIT :limit OFFSET :offset
    """), {"limit": page_size, "offset": offset}).fetchall()

    task_ids = [r[0] for r in task_rows]
    task_map = {r[0]: {"taskId": r[0], "status": r[1], "createdAt": str(r[2]) if r[2] else ""} for r in task_rows}

    if task_ids:
        # 批量查这些 task 关联的 shops
        placeholders = ", ".join(f":tid_{i}" for i in range(len(task_ids)))
        params = {f"tid_{i}": tid for i, tid in enumerate(task_ids)}
        detail_rows = session.execute(text(f"""
            SELECT t.task_id, sh.shop_name, s.item_count
            FROM collect_tasks t
            JOIN snapshots s ON s.task_id = t.task_id
            JOIN shops sh ON sh.shop_key = s.shop_key
            WHERE t.task_id IN ({placeholders})
            ORDER BY t.created_at DESC, sh.shop_name
        """), params).fetchall()

        for row in detail_rows:
            tid = row[0]
            entry = task_map[tid]
            entry.setdefault("shops", []).append({
                "shopName": row[1] or "未知店铺",
                "itemCount": row[2],
            })

    items = []
    for tid in task_ids:
        entry = task_map[tid]
        shops = entry.get("shops", [])
        items.append({
            "taskId": entry["taskId"],
            "status": entry["status"],
            "createdAt": entry["createdAt"],
            "shopCount": len(shops),
            "totalItems": sum(s["itemCount"] for s in shops),
            "shops": shops,
        })

    return {
        "items": items,
        "total": total,
        "page": page,
        "pageSize": page_size,
    }


@router.get("/tasks/{task_id}", response_model=CollectTaskResponse)
def get_task(task_id: str, session: Session = Depends(get_session)):
    task = collect_service.get_task(session, task_id)
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")
    return task



def _rollback_shop_after_delete(session: Session, shop_key: str) -> None:
    """删除任务后回滚店铺到最新且任务还在的快照。"""

    # 查剩余快照（从新到旧）
    remaining = session.query(Snapshot).filter(
        Snapshot.shop_key == shop_key
    ).order_by(Snapshot.captured_at.desc()).all()

    # 从新到旧找第一个任务还在的快照
    target_snap = None
    for snap in remaining:
        if snap.task_id:
            task_exists = session.query(CollectTask).filter(
                CollectTask.task_id == snap.task_id,
                CollectTask.status == 'success'
            ).first()
            if task_exists:
                target_snap = snap
                break

    if target_snap:
        # 用找到的快照回滚 shops
        session.query(Shop).filter(Shop.shop_key == shop_key).update({
            Shop.last_scan_at: target_snap.captured_at,
            Shop.item_count: target_snap.item_count,
            Shop.on_sale_count: target_snap.on_sale_count,
            Shop.snapshot_count: len(remaining),
            Shop.is_current_batch: True,
        })

        # 回滚 items 表
        for snap in remaining:
            if snap.id > target_snap.id:
                # 删掉比 target_snap 更新的快照中的 item_records（它们属于被删的任务）
                session.query(ItemRecord).filter(
                    ItemRecord.snapshot_id == snap.id
                ).delete()
        # 用 target_snap 的 item_records 覆盖 items 表
        for rec in session.query(ItemRecord).filter(ItemRecord.snapshot_id == target_snap.id).all():
            item = session.query(Item).filter(Item.item_id == rec.item_id).first()
            if item:
                item.want_count = rec.want_count
                item.view_count = rec.view_count
    else:
        # 所有快照的任务都被删了，清空店铺
        session.query(Shop).filter(Shop.shop_key == shop_key).update({
            Shop.last_scan_at: None,
            Shop.item_count: 0,
            Shop.on_sale_count: 0,
            Shop.snapshot_count: 0,
            Shop.is_current_batch: False,
        })
        # 删除这个店铺的所有商品
        for snap in remaining:
            for rec in session.query(ItemRecord).filter(ItemRecord.snapshot_id == snap.id).all():
                session.query(Item).filter(Item.item_id == rec.item_id).delete()

    session.flush()

@router.delete("/tasks/{task_id}")
def delete_task(task_id: str, session: Session = Depends(get_session)):
    """删除单条采集记录（级联删除关联的 snapshots 和 item_records，并回滚 shops 和 items）。"""
    from backend.dao.snapshot_dao import SnapshotDAO
    from backend.dao.item_record_dao import ItemRecordDAO
    from backend.services.analysis_service import invalidate_cache

    # 0. 删除前记录受影响的店铺
    affected_snaps = session.query(Snapshot).filter(Snapshot.task_id == task_id).all()
    affected_shop_keys = list(set(s.shop_key for s in affected_snaps))
    snap_id_list = [s.id for s in affected_snaps]

    # 1. 删除关联的 item_records
    if snap_id_list:
        ItemRecordDAO.delete_by_snapshot_ids(session, snap_id_list)

    # 2. 删除快照
    for s in affected_snaps:
        session.delete(s)
    session.flush()

    # 3. 删除任务记录
    ok = CollectTaskDAO.delete(session, task_id)
    if not ok and not snap_id_list:
        raise HTTPException(status_code=404, detail="任务不存在")

    # 4. 回滚受影响的店铺
    for shop_key in affected_shop_keys:
        _rollback_shop_after_delete(session, shop_key)

    # 5. 全局重算 is_current_batch（因为 worker 的 clear_all 清掉了所有店的标记）
    all_shops = session.query(Shop).all()
    for shop in all_shops:
        # 找该店铺最新且任务还在的快照
        latest_valid = session.query(Snapshot).filter(
            Snapshot.shop_key == shop.shop_key
        ).order_by(Snapshot.captured_at.desc()).first()
        if latest_valid and latest_valid.task_id:
            task_ok = session.query(CollectTask).filter(
                CollectTask.task_id == latest_valid.task_id,
                CollectTask.status == 'success'
            ).first()
            shop.is_current_batch = task_ok is not None
        else:
            shop.is_current_batch = False

    session.commit()
    invalidate_cache()
    return {
        "ok": True,
        "deleted_snapshots": len(snap_id_list),
    }


@router.post("/tasks/batch-delete")
def batch_delete_tasks(data: dict, session: Session = Depends(get_session)):
    """批量删除采集记录。"""
    from backend.dao.snapshot_dao import SnapshotDAO
    from backend.dao.item_record_dao import ItemRecordDAO
    from backend.services.analysis_service import invalidate_cache

    task_ids = data.get("task_ids", [])
    if not task_ids:
        raise HTTPException(status_code=400, detail="task_ids 不能为空")

    deleted_count = 0
    total_snapshots = 0
    all_affected_shop_keys: set[str] = set()
    for task_id in task_ids:
        affected_snaps = session.query(Snapshot).filter(Snapshot.task_id == task_id).all()
        for s in affected_snaps:
            all_affected_shop_keys.add(s.shop_key)
        snap_id_list = [s.id for s in affected_snaps]

        if snap_id_list:
            ItemRecordDAO.delete_by_snapshot_ids(session, snap_id_list)
        for s in affected_snaps:
            session.delete(s)
        session.flush()

        ok = CollectTaskDAO.delete(session, task_id)
        if ok or snap_id_list:
            deleted_count += 1
            total_snapshots += len(snap_id_list)

    for shop_key in all_affected_shop_keys:
        _rollback_shop_after_delete(session, shop_key)

    # 全局重算 is_current_batch
    for shop in session.query(Shop).all():
        latest_valid = session.query(Snapshot).filter(
            Snapshot.shop_key == shop.shop_key
        ).order_by(Snapshot.captured_at.desc()).first()
        if latest_valid and latest_valid.task_id:
            task_ok = session.query(CollectTask).filter(
                CollectTask.task_id == latest_valid.task_id,
                CollectTask.status == 'success'
            ).first()
            shop.is_current_batch = task_ok is not None
        else:
            shop.is_current_batch = False

    session.commit()
    invalidate_cache()
    return {
        "ok": True,
        "deleted_tasks": deleted_count,
        "deleted_snapshots": total_snapshots,
    }
