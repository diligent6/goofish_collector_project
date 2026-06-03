from typing import Optional

from backend.schemas.base import CamelModel
from backend.schemas.group import GroupConfig, GroupInfo
from backend.schemas.shop import ShopView


class AnalysisTotals(CamelModel):
    total_want: int = 0
    total_view: int = 0
    want_delta: int = 0
    view_delta: int = 0


class AnalysisResponse(CamelModel):
    schema_version: int = 2
    exported_at: str
    exported_at_display: str
    shop_count: int = 0
    total_snapshots: int = 0
    shops: list[ShopView] = []
    shop_groups: GroupConfig = GroupConfig()
    totals: AnalysisTotals = AnalysisTotals()