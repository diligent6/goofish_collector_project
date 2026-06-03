from __future__ import annotations

from datetime import datetime
from typing import Optional

from sqlalchemy.orm import Session

from backend.dao.shop_dao import ShopDAO
from backend.dao.snapshot_dao import SnapshotDAO
from backend.dao.item_dao import ItemDAO
from backend.dao.item_record_dao import ItemRecordDAO
from backend.dao.group_dao import ShopGroupDAO, ShopGroupAssignDAO
from backend.schemas.analysis import AnalysisResponse
from backend.schemas.shop import (
    ShopView, ShopStats, SnapshotView, ItemView,
    ItemHistory, ItemHistoryRecord,
)
from backend.schemas.group import GroupConfig, GroupInfo

_cached_analysis: Optional[AnalysisResponse] = None


def invalidate_cache() -> None:
    global _cached_analysis
    _cached_analysis = None


def get_analysis(session: Session, refresh: bool = False) -> AnalysisResponse:
    global _cached_analysis

    if not refresh and _cached_analysis is not None:
        return _cached_analysis

    _cached_analysis = _build_analysis_data(session)
    return _cached_analysis


def _build_analysis_data(session: Session) -> AnalysisResponse:
    shops = ShopDAO.get_all(session)
    shop_views: list[ShopView] = []

    for shop in shops:
        snapshots = SnapshotDAO.get_by_shop(session, shop.shop_key)
        snapshot_views = []
        for s in snapshots:
            records = ItemRecordDAO.get_by_snapshot(session, s.id)
            total_want = sum(r.want_count for r in records) if records else 0
            total_view = sum(r.view_count for r in records) if records else 0
            snapshot_views.append(SnapshotView(
                snapshot_id=s.snapshot_id,
                captured_at=s.captured_at,
                scan_status=s.scan_status,
                status_message=s.status_message,
                scan_limit=s.scan_limit,
                detail_interval=s.detail_interval,
                item_count=s.item_count,
                on_sale_count=s.on_sale_count,
                total_want=total_want,
                total_view=total_view,
            ))
        latest = snapshot_views[-1] if snapshot_views else None

        items: list[ItemView] = []
        item_histories: dict[str, ItemHistory] = {}

        if latest:
            # 获取最新快照中的商品 ID 集合
            latest_snap_obj = snapshots[-1]
            items_in_latest_snap: set[str] = set()
            for rec in ItemRecordDAO.get_by_snapshot(session, latest_snap_obj.id):
                items_in_latest_snap.add(rec.item_id)

            item_ids: set[str] = set()
            for snap in snapshots:
                records = ItemRecordDAO.get_by_snapshot(session, snap.id)
                for record in records:
                    item_ids.add(record.item_id)

            for item_id in item_ids:
                item = ItemDAO.get_by_id(session, item_id)
                if item:
                    is_in_latest = item_id in items_in_latest_snap
                    items.append(ItemView(
                        item_id=item.item_id,
                        item_key=item.item_key,
                        item_url=item.item_url,
                        title=item.title or f"商品 {item.item_id}",
                        want_count=item.want_count,
                        view_count=item.view_count,
                        is_in_latest_snapshot=is_in_latest,
                    ))

                    records = ItemRecordDAO.get_by_item(session, item_id)
                    record_list: list[ItemHistoryRecord] = []
                    prev_inquiry_rate: float | None = None
                    record_count = len(records)
                    for idx, r in enumerate(records):
                        inquiry_rate = (
                            r.want_count / r.view_count
                            if r.view_count > 0 else None
                        )
                        inquiry_rate_display = (
                            f"{r.want_count / r.view_count * 100:.2f}%"
                            if r.view_count > 0 else "-"
                        )
                        inquiry_rate_delta = None
                        if inquiry_rate is not None and prev_inquiry_rate is not None:
                            inquiry_rate_delta = round(inquiry_rate - prev_inquiry_rate, 4)
                        # 不在最新快照中的商品，最后一条记录的 delta 归零（本次未采集到）
                        want_delta = r.want_delta
                        view_delta = r.view_delta
                        if not is_in_latest and idx == record_count - 1:
                            want_delta = 0
                            view_delta = 0
                        record_list.append(ItemHistoryRecord(
                            captured_at=r.captured_at,
                            captured_at_display=_format_datetime(r.captured_at),
                            want_count=r.want_count,
                            view_count=r.view_count,
                            want_delta=want_delta,
                            view_delta=view_delta,
                            inquiry_rate=inquiry_rate,
                            inquiry_rate_display=inquiry_rate_display,
                            inquiry_rate_delta=inquiry_rate_delta,
                        ))
                        if inquiry_rate is not None:
                            prev_inquiry_rate = inquiry_rate

                    latest_record = record_list[-1] if record_list else None
                    item_histories[item_id] = ItemHistory(
                        item_id=item_id,
                        title=item.title or "",
                        item_url=item.item_url or "",
                        records=record_list,
                        latest_want=latest_record.want_count if latest_record else 0,
                        latest_view=latest_record.view_count if latest_record else 0,
                    )

        total_want = sum(i.want_count for i in items)
        total_view = sum(i.view_count for i in items)

        want_delta = 0
        view_delta = 0
        if len(snapshots) >= 2:
            latest_snap = snapshots[-1]
            prev_snap = snapshots[-2]

            latest_records = {
                r.item_id: r
                for r in ItemRecordDAO.get_by_snapshot(session, latest_snap.id)
            }
            prev_records = {
                r.item_id: r
                for r in ItemRecordDAO.get_by_snapshot(session, prev_snap.id)
            }

            for iid, record in latest_records.items():
                if iid in prev_records:
                    want_delta += max(0, record.want_count - prev_records[iid].want_count)
                    view_delta += max(0, record.view_count - prev_records[iid].view_count)

        # 店铺级询单率与增量
        inquiry_rate = (total_want / total_view * 100) if total_view > 0 else 0.0
        inquiry_rate_delta = 0.0
        if len(snapshots) >= 2 and total_view > 0:
            prev_total_want = total_want - want_delta
            prev_total_view = total_view - view_delta
            if prev_total_view > 0:
                prev_inquiry_rate = (prev_total_want / prev_total_view * 100)
                inquiry_rate_delta = round(inquiry_rate - prev_inquiry_rate, 2)

        # 在售数增量
        on_sale_delta = 0
        if len(snapshot_views) >= 2:
            on_sale_delta = snapshot_views[-1].on_sale_count - snapshot_views[-2].on_sale_count

        shop_view = ShopView(
            shop_key=shop.shop_key,
            shop_identity=shop.shop_identity,
            shop_url=shop.shop_url,
            shop_name=shop.shop_name or shop.shop_identity or "未命名店铺",
            shop_name_customized=bool(shop.shop_name_customized),
            created_at=shop.created_at,
            created_at_display=_format_datetime(shop.created_at),
            updated_at=shop.updated_at,
            last_scan_at=shop.last_scan_at,
            last_scan_display=_format_datetime(shop.last_scan_at),
            last_scan_status=shop.last_scan_status or "",
            snapshot_count=shop.snapshot_count,
            item_count=shop.item_count,
            on_sale_count=shop.on_sale_count or 0,
            is_current_batch=bool(shop.is_current_batch),
            scan_limit=shop.scan_limit,
            snapshots=snapshot_views,
            latest_snapshot=latest,
            items=items,
            item_histories=item_histories,
            stats=ShopStats(
                total_want=total_want,
                total_view=total_view,
                want_delta=want_delta,
                view_delta=view_delta,
                inquiry_rate=inquiry_rate,
                inquiry_rate_delta=inquiry_rate_delta,
                on_sale_delta=on_sale_delta,
            ),
        )
        shop_views.append(shop_view)

    shop_views.sort(key=lambda s: s.updated_at or "", reverse=True)

    assign_map = ShopGroupAssignDAO.get_assignments(session)
    groups = ShopGroupDAO.get_all(session)
    group_map = {g.id: g.name for g in groups}

    for sv in shop_views:
        gid = assign_map.get(sv.shop_key)
        if gid is not None and gid in group_map:
            sv.group_id = str(gid)
            sv.group_name = group_map.get(gid, "")
        else:
            sv.group_id = ""
            sv.group_name = ""

    group_config = GroupConfig(
        groups=[GroupInfo(id=str(g.id), name=g.name) for g in groups],
        assignments={k: str(v) for k, v in assign_map.items()},
    )

    return AnalysisResponse(
        schema_version=2,
        exported_at=datetime.now().isoformat(),
        exported_at_display=datetime.now().strftime("%Y-%m-%d %H:%M"),
        shop_count=len(shop_views),
        total_snapshots=sum(len(sv.snapshots) for sv in shop_views),
        shops=shop_views,
        shop_groups=group_config,
    )


def _format_datetime(dt_str: Optional[str]) -> str:
    if not dt_str:
        return ""
    try:
        if "T" in dt_str:
            dt = datetime.fromisoformat(dt_str.replace("Z", "+00:00"))
        else:
            dt = datetime.fromisoformat(dt_str)
        return dt.strftime("%m/%d %H:%M")
    except (ValueError, TypeError):
        return dt_str
