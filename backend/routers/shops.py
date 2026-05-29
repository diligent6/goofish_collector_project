from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from database import get_session
from schemas.shop import ShopNameRequest
from services import shop_service

router = APIRouter(prefix="/api", tags=["shops"])


@router.post("/shop-name")
def rename_shop(request: ShopNameRequest, session: Session = Depends(get_session)):
    shop_key = request.shop_key.strip()
    shop_name = request.shop_name.strip()

    if not shop_key or not shop_name:
        raise HTTPException(status_code=400, detail="shopKey和shopName不能为空")

    if len(shop_name) > 40:
        raise HTTPException(status_code=400, detail="shopName长度不能超过40字符")

    result = shop_service.rename_shop(session, shop_key, shop_name)
    if result is None:
        raise HTTPException(status_code=404, detail="店铺不存在")

    return result
