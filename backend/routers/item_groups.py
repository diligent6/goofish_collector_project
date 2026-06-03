"""商品分组相关 API 路由。"""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from backend.database import get_session
from backend.services import group_service

router = APIRouter(prefix="/api/item-groups", tags=["item-groups"])


@router.get("")
def get_item_groups(session: Session = Depends(get_session)):
    """获取商品分组配置"""
    return group_service.get_item_groups(session)


@router.put("")
def save_item_groups(config: dict, session: Session = Depends(get_session)):
    """保存商品分组配置"""
    return group_service.save_item_groups(session, config)