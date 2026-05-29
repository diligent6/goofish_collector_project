from sqlalchemy.orm import Session

from dao.shop_dao import ShopDAO
from services.analysis_service import invalidate_cache


def rename_shop(session: Session, shop_key: str, shop_name: str) -> dict:
    if not ShopDAO.update_name(session, shop_key, shop_name):
        return None
    invalidate_cache()
    return {
        "ok": True,
        "shopKey": shop_key,
        "shopName": shop_name,
        "shopNameCustomized": True,
    }
