from typing import Optional

from schemas.base import CamelModel
from schemas.shop import ShopView
from schemas.group import GroupConfig


class AnalysisResponse(CamelModel):
    schema_version: int = 2
    exported_at: str = ""
    exported_at_display: str = ""
    shop_count: int = 0
    total_snapshots: int = 0
    shops: list[ShopView] = []
    shop_groups: Optional[GroupConfig] = None
