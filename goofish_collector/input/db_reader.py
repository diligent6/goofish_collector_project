"""数据库输入读取器。

从 shared/database.py 的 shop_links / item_links 表读取待采集 URL，
作为 ExcelShopReader 的替代方案，供 worker 进程直接消费。
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Optional

_current_file = Path(__file__).resolve()
_project_root = _current_file.parent.parent.parent
sys.path.insert(0, str(_project_root))

from shared.database import get_db


class DbShopLinkReader:
    """从 shop_links 表读取店铺采集目标。"""

    def __init__(self, link_id: Optional[str] = None):
        self.link_id = link_id

    def load_shop_urls(self) -> list[str]:
        """返回 URL 列表（兼容 ExcelShopReader 接口）。"""
        return [t["url"] for t in self.load_targets()]

    def load_targets(self) -> list[dict]:
        """返回 [{linkId, url, note}, ...]。
        如指定 link_id，只返回该单条。"""
        conn = get_db()
        try:
            if self.link_id:
                rows = conn.execute(
                    'SELECT id, url, note FROM shop_links WHERE id = ?',
                    (self.link_id,),
                ).fetchall()
            else:
                rows = conn.execute(
                    'SELECT id, url, note FROM shop_links ORDER BY created_at DESC',
                ).fetchall()
            return [{"linkId": r["id"], "url": r["url"], "note": r["note"]} for r in rows]
        finally:
            conn.close()


class DbItemLinkReader:
    """从 item_links 表读取商品采集目标。"""

    def __init__(self, link_id: Optional[str] = None):
        self.link_id = link_id

    def load_item_targets(self) -> list[dict]:
        conn = get_db()
        try:
            if self.link_id:
                rows = conn.execute(
                    'SELECT id, url, note FROM item_links WHERE id = ?',
                    (self.link_id,),
                ).fetchall()
            else:
                rows = conn.execute(
                    'SELECT id, url, note FROM item_links ORDER BY created_at DESC',
                ).fetchall()
            return [{"linkId": r["id"], "url": r["url"], "note": r["note"]} for r in rows]
        finally:
            conn.close()
