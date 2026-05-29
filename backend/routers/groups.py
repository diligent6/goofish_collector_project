from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from database import get_session
from services import group_service

router = APIRouter(prefix="/api", tags=["groups"])


@router.get("/shop-groups")
def get_shop_groups(session: Session = Depends(get_session)):
    return group_service.get_groups(session)


@router.post("/shop-groups")
def save_shop_groups(config: dict, session: Session = Depends(get_session)):
    return group_service.save_groups(session, config)
