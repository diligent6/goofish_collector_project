"""商品分析页面 — 独立商品管理 API。

数据源是 manual_items + manual_item_records 表，
与店铺采集的商品完全独立。
"""

from __future__ import annotations

from datetime import date, datetime
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from backend.database import get_session
from backend.dao.manual_item_dao import ManualItemDAO, ManualItemRecordDAO
from backend.dao.item_group_dao import ItemGroupDAO

router = APIRouter(prefix="/api/analytics/items", tags=["analytics-items"])


def _fmt_display(iso_str: str | None) -> str:
    """把 ISO 时间戳格式化为显示用字符串，如「06-02 10:47」。"""
    if not iso_str:
        return ""
    try:
        dt = datetime.fromisoformat(iso_str.replace("Z", "+00:00"))
        return dt.strftime("%m-%d %H:%M")
    except Exception:
        return iso_str


def _calc_monitor_days(first_collected_at: str | None) -> int:
    """根据首次采集日期计算监控天数。首次采集当天=0，次日起每天+1"""
    if not first_collected_at:
        return 0
    try:
        first = datetime.fromisoformat(first_collected_at.replace("Z", "+00:00")).date()
        diff = (date.today() - first).days
        return max(0, diff)
    except Exception:
        return 0


@router.get("")
def list_items(
    sort: str = "wantDelta",
    keyword: str | None = None,
    session: Session = Depends(get_session),
):
    """获取所有手动管理的商品列表

    sort 可选: wantDelta, viewDelta, wantCount, viewCount, inquiryRate
    keyword: 按标题模糊搜索
    """
    items = ManualItemDAO.get_all(session)
    result = []
    for item in items:
        records = ManualItemRecordDAO.get_by_item(session, item.item_id)
        # 计算增量（records 按 captured_at desc，records[0] 最新）
        want_delta = 0
        view_delta = 0
        if len(records) >= 2:
            want_delta = max(0, records[0].want_count - records[1].want_count)
            view_delta = max(0, records[0].view_count - records[1].view_count)

        inquiry_rate = None
        if item.view_count and item.view_count > 0:
            inquiry_rate = min(1.0, (item.want_count or 0) / item.view_count)

        inquiry_rate_delta = None
        if len(records) >= 2:
            r0_rate = (records[0].want_count / records[0].view_count) if records[0].view_count > 0 else None
            r1_rate = (records[1].want_count / records[1].view_count) if records[1].view_count > 0 else None
            if r0_rate is not None and r1_rate is not None:
                inquiry_rate_delta = round(r0_rate - r1_rate, 4)

        # 逐条查分组名
        group_id = item.group_id
        group_name = ""
        if group_id is not None:
            group = ItemGroupDAO.get_by_id(session, group_id)
            if group:
                group_name = group.name

        result.append({
            "itemId": item.item_id,
            "title": item.title or "",
            "itemUrl": item.item_url or f"https://www.goofish.com/item?id={item.item_id}",
            "shopKey": "",
            "shopName": "",
            "wantCount": item.want_count or 0,
            "viewCount": item.view_count or 0,
            "wantDelta": want_delta,
            "viewDelta": view_delta,
            "inquiryRate": inquiry_rate,
            "inquiryRateDelta": inquiry_rate_delta,
            "lastUpdated": item.last_collected_at or "",
            "monitorDays": _calc_monitor_days(item.first_collected_at),
            "note": item.note or "",
            "firstCollectedAt": item.first_collected_at or "",
            "isCurrentBatch": bool(item.is_current_batch),
            "isPending": False,
            "groupId": group_id,
            "groupName": group_name,
        })

    # 关键词过滤（后端模糊搜索）
    if keyword:
        kw = keyword.lower()
        result = [
            r for r in result
            if kw in r["title"].lower() or kw in r["shopName"].lower()
        ]

    # 排序（降序：大 → 小）
    _sort_key_map = {
        "wantDelta": "wantDelta",
        "viewDelta": "viewDelta",
        "wantCount": "wantCount",
        "viewCount": "viewCount",
        "inquiryRate": "inquiryRate",
    }
    key_name = _sort_key_map.get(sort, "wantDelta")
    result.sort(key=lambda r: r.get(key_name) or 0, reverse=True)

    return {"items": result}


@router.get("/{item_id}/history")
def get_item_history(item_id: str, session: Session = Depends(get_session)):
    """获取单个商品的历史采集记录"""
    item = ManualItemDAO.get_by_id(session, item_id)
    if not item:
        raise HTTPException(status_code=404, detail="商品不存在")

    records = ManualItemRecordDAO.get_by_item(session, item_id)
    record_dicts: list[dict] = []
    prev_inquiry_rate: float | None = None
    # records are in DESC order — iterate reversed to compute deltas chronologically
    for r in reversed(records):
        inquiry_rate = (r.want_count / r.view_count) if r.view_count > 0 else None
        inquiry_rate_display = f"{r.want_count / r.view_count * 100:.2f}%" if r.view_count > 0 else "-"
        inquiry_rate_delta = None
        if inquiry_rate is not None and prev_inquiry_rate is not None:
            inquiry_rate_delta = round(inquiry_rate - prev_inquiry_rate, 4)
        record_dicts.append({
            "capturedAt": r.captured_at,
            "capturedAtDisplay": _fmt_display(r.captured_at),
            "wantCount": r.want_count,
            "viewCount": r.view_count,
            "wantDelta": r.want_delta,
            "viewDelta": r.view_delta,
            "inquiryRate": inquiry_rate,
            "inquiryRateDisplay": inquiry_rate_display,
            "inquiryRateDelta": inquiry_rate_delta,
        })
        if inquiry_rate is not None:
            prev_inquiry_rate = inquiry_rate
    # reverse back to DESC order for the response
    record_dicts.reverse()
    return {
        "itemId": item.item_id,
        "title": item.title or "",
        "itemUrl": item.item_url or "",
        "latestWant": item.want_count or 0,
        "latestView": item.view_count or 0,
        "records": record_dicts,
    }


@router.put("/{item_id}")
def update_item(item_id: str, data: dict, session: Session = Depends(get_session)):
    """更新商品信息"""
    item = ManualItemDAO.update(session, item_id, data)
    if not item:
        raise HTTPException(status_code=404, detail="商品不存在")
    return {"ok": True}


@router.delete("/{item_id}")
def delete_item(item_id: str, session: Session = Depends(get_session)):
    """删除商品"""
    if not ManualItemDAO.delete(session, item_id):
        raise HTTPException(status_code=404, detail="商品不存在")
    return {"ok": True}


@router.post("/batch-delete")
def batch_delete_items(data: dict, session: Session = Depends(get_session)):
    """批量删除商品"""
    item_ids = data.get("item_ids", [])
    if not item_ids:
        raise HTTPException(status_code=400, detail="item_ids 不能为空")
    return ManualItemDAO.batch_delete(session, item_ids)
