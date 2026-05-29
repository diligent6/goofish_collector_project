from typing import Optional

from schemas.base import CamelModel


class ShopNameRequest(CamelModel):
    shop_key: str
    shop_name: str


class ShopNameResponse(CamelModel):
    ok: bool
    shop_key: str
    shop_name: str
    shop_name_customized: bool


class ShopStats(CamelModel):
    total_want: int
    total_view: int
    want_delta: int
    view_delta: int


class SnapshotView(CamelModel):
    snapshot_id: str
    captured_at: str
    scan_status: str
    status_message: Optional[str] = None
    scan_limit: Optional[str] = None
    detail_interval: float = 0
    item_count: int = 0


class ItemView(CamelModel):
    item_id: str
    item_key: Optional[str] = None
    item_url: Optional[str] = None
    title: str
    want_count: int
    view_count: int


class ItemHistoryRecord(CamelModel):
    captured_at: str
    captured_at_display: str
    want_count: int
    view_count: int
    want_delta: int
    view_delta: int
    inquiry_rate: Optional[float] = None
    inquiry_rate_display: str = "-"


class ItemHistory(CamelModel):
    item_id: str
    title: str
    item_url: str = ""
    records: list[ItemHistoryRecord]
    latest_want: int = 0
    latest_view: int = 0


class ShopView(CamelModel):
    shop_key: str
    shop_identity: Optional[str] = None
    shop_url: Optional[str] = None
    shop_name: str
    shop_name_customized: bool
    created_at: Optional[str] = None
    created_at_display: str = ""
    updated_at: Optional[str] = None
    last_scan_at: Optional[str] = None
    last_scan_display: str = ""
    last_scan_status: str = ""
    snapshot_count: int = 0
    item_count: int = 0
    group_id: Optional[str] = None
    group_name: str = "未分组"
    snapshots: list[SnapshotView] = []
    latest_snapshot: Optional[SnapshotView] = None
    items: list[ItemView] = []
    item_histories: dict[str, ItemHistory] = {}
    stats: ShopStats = ShopStats(total_want=0, total_view=0, want_delta=0, view_delta=0)
