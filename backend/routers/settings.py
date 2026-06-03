"""采集设置 API 路由。

全局默认值（default_scan_limit）存储在 app_settings 表，
店铺级覆盖存储在 shops.scan_limit 字段。
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from backend.database import get_session
from backend.dao.shop_dao import ShopDAO
from backend.dao.app_setting_dao import AppSettingDAO
from backend.services.analysis_service import invalidate_cache

router = APIRouter(prefix="/api/shops/config", tags=["settings"])

DEFAULT_SCAN_LIMIT_KEY = "default_scan_limit"
_DEFAULT_SCAN_LIMIT = 100


class ConfigResponse(BaseModel):
    defaultScanLimit: int


class ConfigUpdate(BaseModel):
    defaultScanLimit: int


def _get_default_scan_limit(session: Session) -> int:
    val = AppSettingDAO.get(session, DEFAULT_SCAN_LIMIT_KEY)
    if val is not None:
        try:
            return int(val)
        except (ValueError, TypeError):
            pass
    return _DEFAULT_SCAN_LIMIT


@router.get("", response_model=ConfigResponse)
def get_config(session: Session = Depends(get_session)):
    """获取全局采集配置"""
    return ConfigResponse(defaultScanLimit=_get_default_scan_limit(session))


@router.put("", response_model=ConfigResponse)
def update_config(data: ConfigUpdate, session: Session = Depends(get_session)):
    """更新全局采集配置"""
    limit = data.defaultScanLimit
    if limit < 0:
        raise HTTPException(status_code=400, detail="采集上限不能为负数")
    AppSettingDAO.set(session, DEFAULT_SCAN_LIMIT_KEY, str(limit))
    invalidate_cache()
    return ConfigResponse(defaultScanLimit=limit)
