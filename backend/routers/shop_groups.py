"""店铺分组相关 API 路由。"""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from backend.database import get_session
from backend.services import group_service

router = APIRouter(prefix="/api/shop-groups", tags=["shop-groups"])


@router.get("")
def get_shop_groups(session: Session = Depends(get_session)):
    """获取店铺分组配置"""
    return group_service.get_groups(session)


@router.put("")
def save_shop_groups(config: dict, session: Session = Depends(get_session)):
    """保存店铺分组配置"""
    return group_service.save_groups(session, config)
