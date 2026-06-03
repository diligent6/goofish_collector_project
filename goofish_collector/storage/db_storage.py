from __future__ import annotations

"""
数据库存储适配器 — 供采集系统直接写入 SQLite。

采集完成后，数据直接写入 database/goofish.db，无需 JSON 中间步骤。
后端 API 直接从同一数据库读取数据。

使用共享模块 shared/database.py。
"""

import sys
from pathlib import Path
from typing import Any

_current_file = Path(__file__).resolve()
_project_root = _current_file.parent.parent.parent
sys.path.insert(0, str(_project_root))

from shared.database import (
    DATABASE_PATH,
    init_db,
    get_db,
    ShopDB,
    ItemDB,
    SnapshotDB,
    ItemRecordDB,
)


class DbStorage:
    """采集系统数据库存储适配器。"""

    def __init__(self, db_path: str | None = None):
        if db_path:
            global DATABASE_PATH
            DATABASE_PATH = Path(db_path)
        init_db()

    def save_shop_data(self, shop_data: dict[str, Any]) -> None:
        """
        保存单店铺采集数据到数据库。
        
        Args:
            shop_data: 采集系统返回的店铺数据字典
        """
        conn = get_db()
        try:
            existing_shop = ShopDB.get_by_key(conn, shop_data["shopKey"])
            
            shop_name_to_use = shop_data.get("shopName")
            shop_name_customized = False
            
            if existing_shop and existing_shop.get("shop_name_customized"):
                shop_name_to_use = existing_shop["shop_name"]
                shop_name_customized = True

            # 保留已有的自定义 scan_limit，避免 INSERT OR REPLACE 将其抹掉
            existing_scan_limit = existing_shop.get("scan_limit") if existing_shop else None
            
            latest_snapshot = shop_data.get("snapshots", [{}])[-1]
            latest_items = latest_snapshot.get("items", [])

            on_sale_count_val = latest_snapshot.get("onSaleCount", 0)
            print(f"  DEBUG db_storage: onSaleCount={on_sale_count_val} (from snapshot keys={list(latest_snapshot.keys())})")
            ShopDB.create_or_update(conn, {
                "shopKey": shop_data["shopKey"],
                "shopIdentity": shop_data.get("shopIdentity"),
                "shopUrl": shop_data.get("shopUrl"),
                "shopName": shop_name_to_use,
                "shopNameCustomized": shop_name_customized,
                "createdAt": shop_data.get("createdAt"),
                "updatedAt": shop_data.get("updatedAt"),
                "lastScanAt": shop_data.get("updatedAt"),
                "lastScanStatus": latest_snapshot.get("scanStatus"),
                "snapshotCount": len(shop_data.get("snapshots", [])),
                "itemCount": len(latest_items),
                "onSaleCount": on_sale_count_val,
                "scanLimit": existing_scan_limit,
            })

            for snapshot_data in shop_data.get("snapshots", []):
                snapshot = SnapshotDB.create_or_update(conn, {
                    "snapshotId": snapshot_data["snapshotId"],
                    "shopKey": shop_data["shopKey"],
                    "capturedAt": snapshot_data["capturedAt"],
                    "scanStatus": snapshot_data.get("scanStatus", "completed"),
                    "statusMessage": snapshot_data.get("statusMessage"),
                    "scanLimit": snapshot_data.get("scanLimit"),
                    "detailInterval": snapshot_data.get("detailInterval", 0),
                    "itemCount": len(snapshot_data.get("items", [])),
                    "onSaleCount": snapshot_data.get("onSaleCount", 0),
                    "taskId": snapshot_data.get("taskId"),
                })

                for item_data in snapshot_data.get("items", []):
                    if item_data.get("detailStatus") != "success":
                        continue

                    ItemDB.create_or_update(conn, {
                        "itemId": item_data["itemId"],
                        "itemKey": item_data.get("itemKey"),
                        "itemUrl": item_data.get("itemUrl"),
                        "title": item_data.get("title"),
                        "wantCount": item_data.get("wantCount", 0),
                        "viewCount": item_data.get("viewCount", 0),
                    })

                    ItemRecordDB.create_or_update(conn, {
                        "itemId": item_data["itemId"],
                        "snapshotId": snapshot["id"],
                        "capturedAt": snapshot_data["capturedAt"],
                        "wantCount": item_data.get("wantCount", 0),
                        "viewCount": item_data.get("viewCount", 0),
                        "wantDelta": 0,
                        "viewDelta": 0,
                    })

            self._update_deltas(conn, shop_data["shopKey"])
            conn.commit()
        finally:
            conn.close()

    def _update_deltas(self, conn, shop_key: str) -> None:
        """计算最新快照相对于上一快照的增量数据。"""
        snapshots = SnapshotDB.get_by_shop(conn, shop_key)
        if not snapshots:
            return

        latest = snapshots[-1]
        latest_records = conn.execute(
            'SELECT * FROM item_records WHERE snapshot_id = ?',
            (latest["id"],)
        ).fetchall()

        if len(snapshots) < 2:
            for record in latest_records:
                conn.execute(
                    'UPDATE item_records SET want_delta=0, view_delta=0 WHERE id = ?',
                    (record["id"],)
                )
            return

        prev = snapshots[-2]
        prev_records = {
            r["item_id"]: (r["want_count"], r["view_count"])
            for r in conn.execute(
                'SELECT * FROM item_records WHERE snapshot_id = ?',
                (prev["id"],)
            ).fetchall()
        }

        for record in latest_records:
            if record["item_id"] in prev_records:
                want_delta = max(0, record["want_count"] - prev_records[record["item_id"]][0])
                view_delta = max(0, record["view_count"] - prev_records[record["item_id"]][1])
                conn.execute(
                    'UPDATE item_records SET want_delta=?, view_delta=? WHERE id = ?',
                    (want_delta, view_delta, record["id"])
                )
            else:
                conn.execute(
                    'UPDATE item_records SET want_delta=0, view_delta=0 WHERE id = ?',
                    (record["id"],)
                )

    def load_all_shops(self) -> list[dict]:
        """加载所有店铺数据（用于检查已有数据）。"""
        conn = get_db()
        try:
            return ShopDB.get_all(conn)
        finally:
            conn.close()

    @property
    def db_path(self) -> Path:
        """返回数据库文件路径。"""
        return DATABASE_PATH
