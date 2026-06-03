"""分析数据相关 API 路由。"""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from backend.database import get_session
from backend.services import analysis_service

router = APIRouter(prefix="/api/analysis", tags=["analysis"])


@router.get("")
def get_analysis(refresh: bool = False, session: Session = Depends(get_session)):
    """获取分析数据（店铺、商品、历史记录等）"""
    return analysis_service.get_analysis(session, refresh)


@router.post("/invalidate")
def invalidate_analysis_cache():
    """清空后端分析数据缓存，强制下次请求重新构建。"""
    analysis_service.invalidate_cache()
    return {"ok": True}


@router.get("/raw")
def get_raw_analysis(refresh: bool = False, session: Session = Depends(get_session)):
    """获取原始分析数据（用于导出）"""
    return analysis_service.get_analysis(session, refresh)