"""
商品 URL 中间存储 — 两阶段拆分的桥梁。

阶段1 产出 cache/item_urls.json，阶段2 读取并采集详情。
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from utils import beijing_now_iso


def default_urls_path() -> Path:
    """默认 URL 中间文件路径。"""
    return Path("cache") / "item_urls.json"


class ItemUrlStorage:
    """
    商品 URL 中间存储。

    数据格式：
        {
            "exportedAt": "2026-...",
            "shops": [
                {
                    "shopKey": "https://...",
                    "shopName": "店铺名",
                    "shopUrl": "https://...",
                    "items": [
                        {"itemId": "123", "itemUrl": "https://...", "title": ""},
                        ...
                    ]
                }
            ]
        }
    """

    def __init__(self, json_path: Path | str | None = None):
        if json_path is None:
            self.json_path = default_urls_path()
        elif isinstance(json_path, str):
            self.json_path = Path(json_path)
        else:
            self.json_path = json_path

    def load_shops(self) -> list[dict[str, Any]]:
        """加载中间文件中的店铺 URL 列表。"""
        if not self.json_path.exists():
            return []
        with self.json_path.open("r", encoding="utf-8") as f:
            data = json.load(f)
        return data.get("shops", [])

    def save_shops(self, shops: list[dict[str, Any]]) -> None:
        """保存店铺 URL 列表到中间文件。"""
        self.json_path.parent.mkdir(parents=True, exist_ok=True)
        data = {
            "exportedAt": beijing_now_iso(),
            "schemaVersion": 2,
            "shops": shops,
        }
        with self.json_path.open("w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

    def exists(self) -> bool:
        return self.json_path.exists()
