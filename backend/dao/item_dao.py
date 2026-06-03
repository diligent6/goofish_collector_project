from sqlalchemy.orm import Session

from backend.models.item import Item


class ItemDAO:
    @staticmethod
    def get_by_id(session: Session, item_id: str) -> Item | None:
        return session.query(Item).filter(Item.item_id == item_id).first()

    @staticmethod
    def get_by_shop(session: Session, shop_key: str) -> list[Item]:
        return session.query(Item).filter(Item.shop_key == shop_key).all()

    @staticmethod
    def delete_by_shop(session: Session, shop_key: str) -> int:
        """删除指定店铺的所有商品，返回删除行数。"""
        deleted = session.query(Item).filter(Item.shop_key == shop_key).delete(
            synchronize_session=False
        )
        session.flush()
        return deleted

    @staticmethod
    def delete_by_shop_keys(session: Session, shop_keys: list[str]) -> int:
        """批量删除多个店铺的所有商品。"""
        deleted = session.query(Item).filter(Item.shop_key.in_(shop_keys)).delete(
            synchronize_session=False
        )
        session.flush()
        return deleted

    @staticmethod
    def delete_by_id(session: Session, item_id: str) -> bool:
        """删除单个商品，返回是否找到并删除。"""
        item = session.query(Item).filter(Item.item_id == item_id).first()
        if not item:
            return False
        session.delete(item)
        session.flush()
        return True

    @staticmethod
    def get_all(session: Session) -> list[Item]:
        return session.query(Item).all()