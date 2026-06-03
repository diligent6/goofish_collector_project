"""店铺 CRUD API 路由。

注意：shop_key 存储的是完整 URL（如 https://www.goofish.com/personal?userId=xxx），
不能放在 URL 路径中（/ 和 ? 会被路由截断），所以所有 shop_key 都从请求体传递。
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from backend.database import get_session
from backend.dao.shop_dao import ShopDAO
from backend.dao.item_dao import ItemDAO
from backend.dao.item_record_dao import ItemRecordDAO
from backend.schemas.shop import ShopNameResponse
from backend.services.analysis_service import invalidate_cache
from backend.dao.app_setting_dao import AppSettingDAO

DEFAULT_SCAN_LIMIT_KEY = "default_scan_limit"
_DEFAULT_SCAN_LIMIT = 100


def _get_default_scan_limit(session: Session) -> int:
    val = AppSettingDAO.get(session, DEFAULT_SCAN_LIMIT_KEY)
    if val is not None:
        try:
            return int(val)
        except (ValueError, TypeError):
            pass
    return _DEFAULT_SCAN_LIMIT

router = APIRouter(prefix="/api/shops", tags=["shops"])


@router.put("/rename", response_model=ShopNameResponse)
def rename_shop(data: dict, session: Session = Depends(get_session)):
    """重命名店铺 (shop_key 从请求体传入)"""
    shop_key = data.get("shop_key", "").strip()
    name = (data.get("name") or "").strip()
    if not shop_key:
        raise HTTPException(status_code=400, detail="shop_key 不能为空")
    if not name:
        raise HTTPException(status_code=400, detail="名称不能为空")

    ok = ShopDAO.update_name(session, shop_key, name)
    if not ok:
        raise HTTPException(status_code=404, detail="店铺不存在")

    invalidate_cache()
    return ShopNameResponse(
        ok=True,
        shop_key=shop_key,
        shop_name=name,
        shop_name_customized=True,
    )


@router.put("/scan-limit")
def set_shop_scan_limit(data: dict, session: Session = Depends(get_session)):
    """设置店铺采集上限 (shop_key 从请求体传入，scan_limit=null 恢复全局默认)"""
    shop_key = data.get("shop_key", "").strip()
    scan_limit = data.get("scan_limit")
    if not shop_key:
        raise HTTPException(status_code=400, detail="shop_key 不能为空")
    if scan_limit is not None:
        if not isinstance(scan_limit, int) or scan_limit < 0:
            raise HTTPException(status_code=400, detail="scan_limit 必须为非负整数或 null")
    ok = ShopDAO.update_scan_limit(session, shop_key, scan_limit)
    if not ok:
        raise HTTPException(status_code=404, detail="店铺不存在")
    invalidate_cache()
    return {"ok": True, "scan_limit": scan_limit, "effective": scan_limit if scan_limit is not None else _get_default_scan_limit(session)}


@router.delete("")
def delete_shop(data: dict, session: Session = Depends(get_session)):
    """删除店铺 (shop_key 从请求体传入)"""
    shop_key = data.get("shop_key", "").strip()
    if not shop_key:
        raise HTTPException(status_code=400, detail="shop_key 不能为空")

    ok = ShopDAO.delete(session, shop_key)
    if not ok:
        raise HTTPException(status_code=404, detail="店铺不存在")

    invalidate_cache()
    return {"ok": True}


@router.delete("/batch")
def batch_delete_shops(data: dict, session: Session = Depends(get_session)):
    """批量删除店铺 (shop_keys 从请求体传入)"""
    shop_keys = data.get("shop_keys", [])
    if not shop_keys or not isinstance(shop_keys, list):
        raise HTTPException(status_code=400, detail="shop_keys 不能为空且必须为数组")
    if len(shop_keys) == 0:
        return {"ok": True, "deleted": 0}

    deleted = ShopDAO.batch_delete(session, shop_keys)
    invalidate_cache()
    return {"ok": True, "deleted": deleted}


@router.delete("/item/{item_id}")
def delete_shop_item(item_id: str, session: Session = Depends(get_session)):
    """删除店铺采集的商品（从 items + item_records 彻底删除）"""
    # 先删历史记录，再删商品本身（外键约束顺序）
    ItemRecordDAO.delete_by_item_id(session, item_id)
    ok = ItemDAO.delete_by_id(session, item_id)
    if not ok:
        raise HTTPException(status_code=404, detail="商品不存在")
    session.commit()
    invalidate_cache()
    return {"ok": True}
