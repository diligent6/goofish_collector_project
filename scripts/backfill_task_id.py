"""回填 snapshots 表中缺失的 task_id。

策略：对每个缺少 task_id 的 snapshot，找到同店铺且在 snapshot 采集时间之前
最近创建的 collect_task，通过时间窗口匹配。
"""

import sys
from pathlib import Path
from datetime import datetime
from collections import defaultdict

_PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

from sqlalchemy import text
from backend.database import SessionLocal


def _parse_dt(s: str) -> datetime | None:
    """解析各种时间格式为 offset-naive datetime（统一去掉时区信息后比较）。"""
    if not s:
        return None
    try:
        s_clean = s.replace("Z", "+00:00")
        dt = datetime.fromisoformat(s_clean)
        # 去掉时区信息，统一用 naive datetime 比较
        if dt.tzinfo is not None:
            dt = dt.replace(tzinfo=None)
        return dt
    except (ValueError, TypeError):
        pass
    try:
        dt = datetime.fromisoformat(s)
        if dt.tzinfo is not None:
            dt = dt.replace(tzinfo=None)
        return dt
    except (ValueError, TypeError):
        return None


def _format_dt_for_sql(dt: datetime) -> str:
    """转回 ISO 格式用于 SQL 比较。"""
    return dt.isoformat()


def backfill():
    session = SessionLocal()
    try:
        # 1. 收集所有 collect_tasks（shop / batch_shops）
        task_rows = session.execute(text("""
            SELECT task_id, target_kind, target_id, payload, created_at
            FROM collect_tasks
            WHERE target_kind IN ('shop', 'batch_shops')
            ORDER BY created_at
        """)).fetchall()

        if not task_rows:
            print("⚠️ 没有 collect_tasks 数据")
            return

        # 2. 构建 shop_key → task_id 映射的时序列表
        # 先加载 shop_links 得到每个 link_id → shop_key 映射
        link_rows = session.execute(text("""
            SELECT id, shop_key, url FROM shop_links
        """)).fetchall()
        
        link_to_shopkey: dict[str, str] = {}
        for row in link_rows:
            lid = str(row[0])
            l_shop_key = row[1]
            l_url = row[2]
            # shop_key 优先，没有则从 URL 提取
            key = l_shop_key or l_url or ""
            link_to_shopkey[lid] = key

        # 每个 task 可能对应多个 shop_key → 建立 (task_id, shop_key, created_at_dt) 列表
        task_shop_entries: list[tuple[str, str, datetime]] = []

        for tid, kind, target_id, payload, created_at in task_rows:
            if not created_at:
                continue
            dt = _parse_dt(created_at)
            if not dt:
                continue

            if kind == "shop" and target_id:
                shop_key = link_to_shopkey.get(str(target_id), "")
                if shop_key:
                    task_shop_entries.append((tid, shop_key, dt))

            elif kind == "batch_shops":
                # 从 payload JSON 解析 link_id 列表
                shop_ids = []
                if payload:
                    try:
                        import json
                        shop_ids = json.loads(payload) if isinstance(payload, str) else payload
                    except Exception:
                        pass
                if shop_ids:
                    for sid in shop_ids:
                        shop_key = link_to_shopkey.get(str(sid), "")
                        if shop_key:
                            task_shop_entries.append((tid, shop_key, dt))
                else:
                    # payload 为空时标记为全店铺任务
                    # 用 batch_shops 标识，特殊处理
                    task_shop_entries.append((tid, "__BATCH_ALL__", dt))

        # 按 shop_key + 时间排序
        task_shop_entries.sort(key=lambda x: (x[1], x[2]))

        # 按 shop_key 分组
        tasks_by_shop: dict[str, list[tuple[str, datetime]]] = defaultdict(list)
        batch_tasks: list[tuple[str, datetime]] = []
        for tid, shop_key, dt in task_shop_entries:
            if shop_key == "__BATCH_ALL__":
                batch_tasks.append((tid, dt))
            else:
                tasks_by_shop[shop_key].append((tid, dt))

        # 3. 找到所有 task_id IS NULL 的 snapshots
        snap_rows = session.execute(text("""
            SELECT id, shop_key, captured_at FROM snapshots
            WHERE task_id IS NULL
            ORDER BY shop_key, captured_at
        """)).fetchall()

        print(f"📋 待回填: {len(snap_rows)} 个 snapshots")
        print(f"📋 可用 shop tasks: {sum(len(v) for v in tasks_by_shop.values())} 条 (涉及 {len(tasks_by_shop)} 个店铺)")
        print(f"📋 可用 batch tasks (无 payload): {len(batch_tasks)} 条")

        updated = 0
        unmatched = 0

        for row in snap_rows:
            sid, shop_key, captured_at = row
            cap_dt = _parse_dt(captured_at)
            if not cap_dt:
                unmatched += 1
                continue

            best_task_id = None
            best_diff = None

            # 优先匹配同店铺的 shop 任务
            shop_tasks = tasks_by_shop.get(shop_key, [])
            for tid, task_dt in shop_tasks:
                if task_dt <= cap_dt:
                    diff = (cap_dt - task_dt).total_seconds()
                    if best_diff is None or diff < best_diff:
                        best_diff = diff
                        best_task_id = tid

            # 如果没匹配到，尝试 batch_all 任务
            if best_task_id is None:
                for tid, task_dt in batch_tasks:
                    if task_dt <= cap_dt:
                        diff = (cap_dt - task_dt).total_seconds()
                        # 限制 1 小时窗口
                        if diff < 3600 and (best_diff is None or diff < best_diff):
                            best_diff = diff
                            best_task_id = tid

            if best_task_id:
                session.execute(
                    text("UPDATE snapshots SET task_id = :tid WHERE id = :sid"),
                    {"tid": best_task_id, "sid": sid},
                )
                updated += 1
            else:
                unmatched += 1

        session.commit()

        print(f"\n✅ 已回填: {updated}")
        print(f"❌ 未匹配: {unmatched}")

        remaining = session.execute(text("""
            SELECT COUNT(*) FROM snapshots WHERE task_id IS NULL
        """)).scalar()
        if remaining:
            print(f"⚠️ 仍有 {remaining} 个 snapshots 无 task_id（可能无对应任务）")
        else:
            print("🎉 全部回填完成！")

    finally:
        session.close()


if __name__ == "__main__":
    backfill()
