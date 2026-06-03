"""ManualItemStorage — 商品采集（直接按 URL 采集）的写入路径。

写入 manual_items / manual_item_records 表，与 shops / snapshots / items 解耦。
"""

from __future__ import annotations

import sys
from pathlib import Path

_current_file = Path(__file__).resolve()
_project_root = _current_file.parent.parent.parent
sys.path.insert(0, str(_project_root))

from shared.database import DATABASE_PATH, init_db, get_db


class ManualItemStorage:
    """商品采集结果存储适配器。"""

    def __init__(self, db_path: str | None = None):
        if db_path:
            global DATABASE_PATH
            DATABASE_PATH = Path(db_path)
        init_db()

    def save_item_result(
        self,
        item_id: str,
        item_url: str,
        title: str | None,
        want_count: int,
        view_count: int,
        captured_at: str,
    ) -> None:
        """保存一条商品采集结果。

        - 如 manual_items 中无该 item_id，插入并写 first/last_collected_at
        - 如已存在，更新 title/want_count/view_count/last_collected_at
        - 追加一条 manual_item_records，并相对上一条计算 delta
        """
        conn = get_db()
        try:
            cursor = conn.cursor()
            row = cursor.execute(
                'SELECT item_id, want_count, view_count FROM manual_items WHERE item_id = ?',
                (item_id,),
            ).fetchone()

            if row is None:
                cursor.execute(
                    '''INSERT INTO manual_items
                       (item_id, item_url, title, want_count, view_count, first_collected_at, last_collected_at)
                       VALUES (?, ?, ?, ?, ?, ?, ?)''',
                    (item_id, item_url, title, want_count, view_count, captured_at, captured_at),
                )
            else:
                cursor.execute(
                    '''UPDATE manual_items
                       SET item_url = ?, title = COALESCE(?, title),
                           want_count = ?, view_count = ?, last_collected_at = ?
                       WHERE item_id = ?''',
                    (item_url, title, want_count, view_count, captured_at, item_id),
                )

            prev = cursor.execute(
                '''SELECT want_count, view_count FROM manual_item_records
                   WHERE item_id = ? ORDER BY captured_at DESC LIMIT 1''',
                (item_id,),
            ).fetchone()
            want_delta = max(0, want_count - prev["want_count"]) if prev else 0
            view_delta = max(0, view_count - prev["view_count"]) if prev else 0

            cursor.execute(
                '''INSERT INTO manual_item_records
                   (item_id, captured_at, want_count, view_count, want_delta, view_delta)
                   VALUES (?, ?, ?, ?, ?, ?)''',
                (item_id, captured_at, want_count, view_count, want_delta, view_delta),
            )
            conn.commit()
        finally:
            conn.close()

    @property
    def db_path(self) -> Path:
        return DATABASE_PATH
